#define _POSIX_C_SOURCE 200809L
#include "pc_queue.h"

#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct pc_context {
    struct pc_config config; /* Immutable while workers run. */
    size_t total_items;      /* P*K, checked before multiplication. */
    struct pc_queue queue;
    unsigned int *produced, *consumed;
    size_t record_capacity;
    struct pc_result *result;
};

struct worker_args {
    struct pc_context *context;
    size_t index;     /* Producer p or consumer c. */
    size_t completed; /* Written by this worker; main reads only after join. */
};

/* Called inside the queue guard so the oracle follows the FIFO operations. */
static void record_operation(void *opaque, const struct pc_record *record)
{
    struct pc_context *context = opaque;
    struct pc_result *result = context->result;
    struct pc_summary *summary = &result->summary;
    if (result->record_count >= context->record_capacity) {
        pc_sync_fatal("operation record capacity", EOVERFLOW);
    }
    result->records[result->record_count++] = *record;
    size_t count = record->count_after;
    struct item item = record->item;
    enum pc_operation op = record->op;
    if (count > context->config.capacity ||
        context->queue.buffer.head >= context->config.capacity ||
        context->queue.buffer.tail >= context->config.capacity) {
        ++summary->count_errors;
    }
    if (count < summary->min_count) summary->min_count = count;
    if (count > summary->max_count) summary->max_count = count;
    if (record->wait_reason == PC_WAIT_SLOT) ++summary->wait_slot;
    if (record->wait_reason == PC_WAIT_ITEM) ++summary->wait_item;
    if (op == PC_DEQUEUE && record->enqueue_seq != context->queue.dequeues) {
        ++summary->fifo_errors;
    }
    if (item.kind == ITEM_STOP) {
        if (op == PC_ENQUEUE) {
            ++summary->stop_enqueued;
        } else {
            ++summary->stop_dequeued;
            if (record->actor_index < PC_MAX_WORKERS) ++summary->consumer_stops[record->actor_index];
        }
        return;
    }
    if (op == PC_ENQUEUE) ++summary->data_enqueued;
    else ++summary->data_dequeued;
    if (item.id >= context->total_items) {
        ++summary->out_of_range;
        return;
    }
    if (item.value != (int)(item.id % 1000U) + 1) {
        ++summary->value_errors;
    }
    unsigned int *frequency = op == PC_ENQUEUE ? context->produced : context->consumed;
    ++frequency[(size_t)item.id];
}

static void *producer(void *argument)
{
    struct worker_args *args = argument;
    const struct pc_config *config = &args->context->config;
    /* Producer p owns IDs p*K..p*K+K-1, so no two producers share an ID. */
    uint64_t first = (uint64_t)args->index * config->items_per_producer;
    for (size_t j = 0; j < config->items_per_producer; ++j) {
        uint64_t id = first + j;
        struct item item = {ITEM_DATA, id, (int)(id % 1000U) + 1};
        pc_queue_enqueue(&args->context->queue, item, PC_PRODUCER, args->index);
        ++args->completed;
        pc_sleep_ms(config->producer_delay_ms);
    }
    return NULL;
}

static void *consumer(void *argument)
{
    struct worker_args *args = argument;
    for (;;) {
        struct item item = pc_queue_dequeue(&args->context->queue, args->index);
        if (item.kind == ITEM_STOP) {
            return NULL; /* Each consumer takes exactly one STOP. */
        }
        /* Simulated DATA processing and result belong to this worker. */
        ++args->completed;
        pc_sleep_ms(args->context->config.consumer_delay_ms);
    }
}

struct pc_config pc_default_config(void)
{
    return (struct pc_config){8, 1, 1, 20, 0, 0};
}

static int config_valid(const struct pc_config *config)
{
    if (config == NULL || config->capacity == 0 ||
        config->capacity > PC_MAX_CAPACITY ||
        config->capacity > SEM_VALUE_MAX || config->capacity > UINT_MAX ||
        config->producers == 0 || config->producers > PC_MAX_WORKERS ||
        config->consumers == 0 || config->consumers > PC_MAX_WORKERS ||
        config->items_per_producer > PC_MAX_TOTAL_ITEMS ||
        config->producer_delay_ms > PC_MAX_DELAY_MS ||
        config->consumer_delay_ms > PC_MAX_DELAY_MS) {
        return 0;
    }
    size_t capacity = config->capacity, items = config->items_per_producer;
    /* Check P*K before multiplying; then add C STOPs and both operations. */
    if (items != 0 && config->producers > PC_MAX_TOTAL_ITEMS / items) {
        return 0;
    }
    size_t total = config->producers * items;
    size_t entries = total + config->consumers;
    return capacity <= SIZE_MAX / sizeof(struct item) &&
           capacity <= SIZE_MAX / sizeof(uint64_t) &&
           total <= SIZE_MAX / sizeof(unsigned int) &&
           entries <= SIZE_MAX / 2 &&
           2 * entries <= SIZE_MAX / sizeof(struct pc_record) &&
           2 * entries <= UINT64_MAX;
}

static int initialize(struct pc_context *context)
{
    size_t total = context->total_items;
    struct pc_queue *queue = &context->queue;
    int status = pc_queue_init_buffer(queue, context->config.capacity);
    if (status != PC_OK) return status;
    context->record_capacity = 2 * (total + context->config.consumers);
    context->result->records = calloc(context->record_capacity, sizeof(struct pc_record));
    queue->slot_sequence = calloc(context->config.capacity, sizeof(uint64_t));
    if (total > 0) {
        context->produced = calloc(total, sizeof(unsigned int));
        context->consumed = calloc(total, sizeof(unsigned int));
    }
    if (context->result->records == NULL || queue->slot_sequence == NULL ||
        (total > 0 && (context->produced == NULL || context->consumed == NULL))) {
        fprintf(stderr, "pc allocation: insufficient memory\n");
        return PC_RUNTIME_ERROR;
    }
    queue->observer_context = context;
    queue->record = record_operation;
    return pc_queue_init_semaphores(queue);
}

static int cleanup(struct pc_context *context)
{
    int status = pc_queue_destroy(&context->queue);
    free(context->queue.slot_sequence);
    free(context->produced);
    free(context->consumed);
    return status;
}

static void verify(struct pc_context *context,
                   const struct worker_args *producers, size_t producers_created,
                   const struct worker_args *consumers, size_t consumers_created)
{
    struct pc_summary *summary = &context->result->summary;
    const struct pc_record *records = context->result->records;
    size_t record_count = context->result->record_count;
    size_t total = context->total_items, items = context->config.items_per_producer;
    /* No workers remain: main may now read the oracle and buffer without guard. */
    size_t produced_total = 0, processed_total = 0;
    for (size_t p = 0; p < producers_created; ++p) {
        summary->producer_items[p] = producers[p].completed;
        produced_total += producers[p].completed;
    }
    for (size_t c = 0; c < consumers_created; ++c) {
        summary->consumer_items[c] = consumers[c].completed;
        processed_total += consumers[c].completed;
    }
    summary->data_processed = processed_total;
    summary->final_count = context->queue.buffer.count;
    /* Compare actual item copies in the two guarded operation streams, too;
     * metadata alone would not detect a swapped/corrupted payload. */
    size_t next_enqueue = 0;
    for (size_t i = 0; i < record_count; ++i) {
        const struct pc_record *out = &records[i];
        if (out->op != PC_DEQUEUE) continue;
        while (next_enqueue < i && records[next_enqueue].op != PC_ENQUEUE)
            ++next_enqueue;
        if (next_enqueue >= i) {
            ++summary->fifo_errors;
            continue;
        }
        const struct pc_record *in = &records[next_enqueue++];
        if (in->item.kind != out->item.kind || in->item.id != out->item.id ||
            in->item.value != out->item.value || in->enqueue_seq != out->enqueue_seq)
            ++summary->fifo_errors;
    }
    /* ID p*K+j must be enqueued by producer p, and each producer's items must
     * be enqueued and dequeued in j order. */
    size_t next_in[PC_MAX_WORKERS] = {0}, next_out[PC_MAX_WORKERS] = {0};
    for (size_t i = 0; i < record_count; ++i) {
        const struct pc_record *r = &records[i];
        if (r->item.kind != ITEM_DATA || r->item.id >= total) continue;
        size_t owner = (size_t)(r->item.id / items), j = (size_t)(r->item.id % items);
        if (r->op == PC_ENQUEUE) {
            if (r->actor != PC_PRODUCER || r->actor_index != owner || j != next_in[owner])
                ++summary->order_errors;
            next_in[owner] = j + 1;
        } else {
            if (r->actor != PC_CONSUMER || r->actor_index >= consumers_created ||
                j != next_out[owner])
                ++summary->order_errors;
            next_out[owner] = j + 1;
        }
    }
    for (size_t id = 0; id < total; ++id) {
        if (context->produced[id] == 0 || context->consumed[id] == 0) ++summary->missing;
        if (context->produced[id] > 1 || context->consumed[id] > 1) ++summary->duplicate;
    }
    int one_stop_each = 1;
    for (size_t c = 0; c < consumers_created; ++c) {
        if (summary->consumer_stops[c] != 1) one_stop_each = 0;
    }
    const struct pc_config *config = &context->config;
    summary->verified = summary->producers_created == config->producers &&
        summary->consumers_created == config->consumers &&
        summary->producers_joined == config->producers &&
        summary->consumers_joined == config->consumers &&
        summary->data_enqueued == total && summary->data_dequeued == total &&
        produced_total == total && processed_total == total &&
        summary->missing == 0 && summary->duplicate == 0 &&
        summary->out_of_range == 0 && summary->value_errors == 0 &&
        summary->fifo_errors == 0 && summary->order_errors == 0 &&
        summary->count_errors == 0 && summary->final_count == 0 &&
        summary->stop_enqueued == config->consumers &&
        summary->stop_dequeued == config->consumers && one_stop_each &&
        record_count == context->record_capacity;
}

int pc_run(const struct pc_config *config, struct pc_result *result)
{
    if (result == NULL || result->records != NULL || !config_valid(config)) {
        fprintf(stderr, "pc configuration: require N=1..65536, P,C=1..64, "
                "K=0..1000000 with P*K<=1000000, delays=0..60000ms, zero result\n");
        return PC_CONFIG_ERROR;
    }
    *result = (struct pc_result){.config = *config};
    struct pc_context context = {
        .config = *config, .result = result,
        .total_items = config->producers * config->items_per_producer
    };
    int status = initialize(&context);
    if (status != PC_OK) {
        cleanup(&context);
        return status;
    }
    /* Handles and per-worker arguments live in this frame until every join. */
    pthread_t consumers[PC_MAX_WORKERS], producers[PC_MAX_WORKERS];
    struct worker_args consumer_args[PC_MAX_WORKERS], producer_args[PC_MAX_WORKERS];
    struct pc_summary *summary = &result->summary;
    size_t consumers_created = 0, producers_created = 0;
    for (; consumers_created < config->consumers; ++consumers_created) {
        size_t c = consumers_created;
        consumer_args[c] = (struct worker_args){&context, c, 0};
        int error = pthread_create(&consumers[c], NULL, consumer, &consumer_args[c]);
        if (error != 0) {
            fprintf(stderr, "pthread_create consumer %zu: %s\n", c, strerror(error));
            status = PC_RUNTIME_ERROR;
            break;
        }
    }
    summary->consumers_created = consumers_created;
    if (consumers_created == 0) {
        cleanup(&context);
        return PC_RUNTIME_ERROR;
    }
    /* A consumer create error means no producer is started at all. */
    for (; status == PC_OK && producers_created < config->producers; ++producers_created) {
        size_t p = producers_created;
        producer_args[p] = (struct worker_args){&context, p, 0};
        int error = pthread_create(&producers[p], NULL, producer, &producer_args[p]);
        if (error != 0) {
            fprintf(stderr, "pthread_create producer %zu: %s\n", p, strerror(error));
            status = PC_RUNTIME_ERROR;
            break;
        }
    }
    summary->producers_created = producers_created;
    for (size_t p = 0; p < producers_created; ++p) {
        pc_join_checked(producers[p], "pthread_join producer");
        ++summary->producers_joined;
    }
    /* No producer remains, so every DATA still queued precedes every STOP.
     * Consumers may still be active: even this read of count needs guard. */
    summary->data_pending_after_producer_join = pc_queue_count(&context.queue);
    /* One STOP per created consumer; each consumer exits at its first STOP. */
    for (size_t c = 0; c < consumers_created; ++c) {
        pc_queue_enqueue(&context.queue, (struct item){.kind = ITEM_STOP}, PC_MAIN, 0);
    }
    for (size_t c = 0; c < consumers_created; ++c) {
        pc_join_checked(consumers[c], "pthread_join consumer");
        ++summary->consumers_joined;
    }
    verify(&context, producer_args, producers_created, consumer_args, consumers_created);
    if (!summary->verified) status = PC_RUNTIME_ERROR;
    if (cleanup(&context) != PC_OK) status = PC_RUNTIME_ERROR;
    return status;
}

void pc_result_destroy(struct pc_result *result)
{
    if (result != NULL) {
        free(result->records);
        *result = (struct pc_result){0};
    }
}

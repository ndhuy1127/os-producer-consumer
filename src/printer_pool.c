#define _POSIX_C_SOURCE 200809L
#include "printer_pool.h"
#include "pc_queue.h"

#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

struct job {
    size_t user; /* 0-based; printed as U01, U02, ... */
    int pages;
    unsigned int gap_ms;
};

enum event_type {
    WAIT_SLOT, WAIT_ITEM, ENQUEUE, DEQUEUE, PRINT_START, PRINT_DONE, STOP_ENQUEUE, STOP_DEQUEUE
};

struct event {
    enum event_type type;
    uint64_t elapsed_ms;
    size_t printer; /* Meaningful only when has_printer(type). */
    struct pc_record record;
};

static const struct {
    const char *name, *label;
} event_labels[] = {
    [WAIT_SLOT] = {"WAIT_SLOT", "CHỜ CHỖ TRỐNG"},
    [WAIT_ITEM] = {"WAIT_ITEM", "MÁY CHỜ LỆNH"},
    [ENQUEUE] = {"ENQUEUE", "ĐÃ GỬI"},
    [DEQUEUE] = {"DEQUEUE", "ĐÃ LẤY LỆNH"},
    [PRINT_START] = {"PRINT_START", "BẮT ĐẦU IN"},
    [PRINT_DONE] = {"PRINT_DONE", "IN XONG"},
    [STOP_ENQUEUE] = {"STOP_ENQUEUE", "GỬI STOP"},
    [STOP_DEQUEUE] = {"STOP_DEQUEUE", "NHẬN STOP"}
};

struct printer_count { /* Written only by its printer. Read after join. */
    size_t documents, pages, stops;
};

/* Facts derived from the trace alone, compared with the thread counters. */
struct replay {
    size_t documents, pages, stop_enqueued, stop_dequeued;
    size_t wait_slot, wait_item, max_count, max_printing;
    size_t overtakes; /* Jobs finished while an earlier-queued job was not. */
};

struct pool {
    struct pool_config config;
    struct pc_queue queue;
    struct job *jobs;
    size_t job_count;
    struct event *events;
    size_t event_capacity;
    atomic_size_t event_count;
    atomic_bool cancelled;
    struct timespec started_at;
    struct printer_count printers[POOL_MAX_THREADS];
    size_t users_created, users_joined, printers_created, printers_joined;
    size_t final_count;
};

struct worker_args {
    struct pool *pool;
    size_t index;
};

/* The shared queue reports a wait without saying who waits. Each printer sets
 * its own copy once, so capture_wait can name the machine without changing
 * pc_queue or the core that also uses it. */
static _Thread_local size_t current_printer;

static bool has_printer(enum event_type type)
{
    return type == WAIT_ITEM || type == DEQUEUE || type == PRINT_START ||
           type == PRINT_DONE || type == STOP_DEQUEUE;
}

static void capture(struct pool *pool, enum event_type type, struct pc_record record)
{
    /* Each thread owns its reserved entry. Main reads the trace after all joins. */
    size_t index = atomic_fetch_add_explicit(&pool->event_count, 1, memory_order_relaxed);
    if (index >= pool->event_capacity) pc_sync_fatal("printer pool event capacity", EOVERFLOW);
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) pc_sync_fatal("clock_gettime printer pool", errno);
    int64_t elapsed_ns = (int64_t)(now.tv_sec - pool->started_at.tv_sec) * 1000000000 +
                         (now.tv_nsec - pool->started_at.tv_nsec);
    pool->events[index] = (struct event){type, (uint64_t)(elapsed_ns / 1000000), current_printer, record};
}

static void capture_queue(void *opaque, const struct pc_record *record)
{
    enum event_type type;
    if (record->item.kind == ITEM_STOP) type = record->op == PC_ENQUEUE ? STOP_ENQUEUE : STOP_DEQUEUE;
    else type = record->op == PC_ENQUEUE ? ENQUEUE : DEQUEUE;
    capture(opaque, type, *record);
}

static void capture_wait(void *opaque, enum pc_wait_reason reason, struct item item)
{
    capture(opaque, reason == PC_WAIT_ITEM ? WAIT_ITEM : WAIT_SLOT, (struct pc_record){.item = item});
}

static void *submit_jobs(void *opaque)
{
    const struct worker_args *args = opaque;
    struct pool *pool = args->pool;
    for (size_t j = 0; j < pool->config.jobs_per_user; ++j) {
        size_t id = args->index * pool->config.jobs_per_user + j;
        pc_sleep_ms(pool->jobs[id].gap_ms);
        if (atomic_load(&pool->cancelled)) break;
        pc_queue_enqueue(&pool->queue, (struct item){ITEM_DATA, id, pool->jobs[id].pages},
                         PC_PRODUCER, args->index);
    }
    return NULL;
}

static void *print_jobs(void *opaque)
{
    const struct worker_args *args = opaque;
    struct pool *pool = args->pool;
    struct printer_count *mine = &pool->printers[args->index];
    current_printer = args->index;
    for (;;) {
        struct item item = pc_queue_dequeue(&pool->queue, args->index);
        if (item.kind == ITEM_STOP) {
            ++mine->stops;
            return NULL;
        }
        if (item.id >= pool->job_count || item.value != pool->jobs[item.id].pages)
            pc_sync_fatal("printer pool job payload", EINVAL);
        struct pc_record record = {.item = item};
        capture(pool, PRINT_START, record);
        pc_sleep_ms(pool->config.page_ms * (unsigned int)item.value); /* Outside guard. */
        capture(pool, PRINT_DONE, record);
        ++mine->documents;
        mine->pages += (size_t)item.value;
    }
}

static int run_workers(struct pool *pool)
{
    pthread_t printers[POOL_MAX_THREADS], users[POOL_MAX_THREADS];
    struct worker_args printer_args[POOL_MAX_THREADS], user_args[POOL_MAX_THREADS];
    int error = 0;
    for (size_t m = 0; m < pool->config.printers; ++m) {
        printer_args[m] = (struct worker_args){pool, m};
        error = pthread_create(&printers[m], NULL, print_jobs, &printer_args[m]);
        if (error != 0) {
            fprintf(stderr, "printer pool: pthread_create printer M%zu: %s\n", m + 1, strerror(error));
            break;
        }
        ++pool->printers_created;
    }
    /* Users start only when every printer exists, so nobody fills a queue that
     * has no reader. */
    for (size_t u = 0; error == 0 && u < pool->config.users; ++u) {
        user_args[u] = (struct worker_args){pool, u};
        error = pthread_create(&users[u], NULL, submit_jobs, &user_args[u]);
        if (error != 0) {
            fprintf(stderr, "printer pool: pthread_create user U%02zu: %s\n", u + 1, strerror(error));
            atomic_store(&pool->cancelled, true);
            break;
        }
        ++pool->users_created;
    }
    for (size_t u = 0; u < pool->users_created; ++u) {
        pc_join_checked(users[u], "pthread_join printer pool user");
        ++pool->users_joined;
    }
    /* All DATA is queued. FIFO puts it before these STOPs, and a printer leaves
     * after one STOP, so one STOP per printer ends them all. */
    for (size_t m = 0; m < pool->printers_created; ++m)
        pc_queue_enqueue(&pool->queue, (struct item){.kind = ITEM_STOP}, PC_MAIN, 0);
    for (size_t m = 0; m < pool->printers_created; ++m) {
        pc_join_checked(printers[m], "pthread_join printer pool printer");
        ++pool->printers_joined;
    }
    return error == 0 ? PC_OK : PC_RUNTIME_ERROR;
}

/* Replay the trace. Jobs leave the queue in the order they entered it. Several
 * printers may finish them in a different order, so PRINT_DONE is checked per
 * printer and overtakes are only counted. Return false on the first violation;
 * rank[] (enqueue position + 1, 0 = not queued) and order[], finished[] are
 * caller-provided zeroed arrays of job_count entries. */
static bool replay_trace(const struct pool *pool, struct replay *seen,
                         size_t *rank, size_t *order, bool *finished)
{
    enum { IDLE, HOLDING, PRINTING, STOPPED } state[POOL_MAX_THREADS] = {IDLE};
    uint64_t current[POOL_MAX_THREADS] = {0};
    size_t next_job[POOL_MAX_THREADS] = {0};
    size_t enqueues = 0, dequeues = 0, printing = 0, oldest = 0;
    const size_t per_user = pool->config.jobs_per_user;
    size_t count = atomic_load_explicit(&pool->event_count, memory_order_relaxed);
    for (size_t i = 0; i < count; ++i) {
        const struct event *event = &pool->events[i];
        const struct pc_record *record = &event->record;
        const struct item item = record->item;
        const size_t m = event->printer;
        if (item.kind == ITEM_DATA &&
            (item.id >= pool->job_count || item.value != pool->jobs[item.id].pages)) return false;
        if (has_printer(event->type) && m >= pool->config.printers) return false;
        switch (event->type) {
        case WAIT_SLOT:
            ++seen->wait_slot;
            continue;
        case WAIT_ITEM:
            if (state[m] != IDLE) return false;
            ++seen->wait_item;
            continue;
        case PRINT_START:
            if (state[m] != HOLDING || current[m] != item.id) return false;
            state[m] = PRINTING;
            if (++printing > seen->max_printing) seen->max_printing = printing;
            continue;
        case PRINT_DONE:
            if (state[m] != PRINTING || current[m] != item.id) return false;
            state[m] = IDLE;
            --printing;
            ++seen->documents;
            seen->pages += (size_t)item.value;
            finished[item.id] = true;
            if (rank[item.id] - 1 != oldest) ++seen->overtakes;
            while (oldest < pool->job_count && rank[order[oldest]] == oldest + 1 &&
                   finished[order[oldest]]) ++oldest;
            continue;
        case ENQUEUE:
            /* Each user submits its own jobs in order, exactly once. */
            if (record->actor != PC_PRODUCER || record->actor_index != item.id / per_user ||
                next_job[record->actor_index]++ != item.id % per_user) return false;
            order[enqueues] = item.id;
            rank[item.id] = enqueues + 1;
            break;
        case DEQUEUE:
            if (dequeues >= enqueues || dequeues >= pool->job_count || order[dequeues] != item.id ||
                record->actor_index != m || state[m] != IDLE) return false;
            state[m] = HOLDING;
            current[m] = item.id;
            break;
        case STOP_ENQUEUE:
            if (enqueues < pool->job_count || record->actor != PC_MAIN) return false;
            ++seen->stop_enqueued;
            break;
        case STOP_DEQUEUE:
            if (dequeues < pool->job_count || dequeues >= enqueues || state[m] != IDLE) return false;
            state[m] = STOPPED;
            ++seen->stop_dequeued;
            break;
        }
        uint64_t sequence = record->op == PC_ENQUEUE ? ++enqueues : ++dequeues;
        size_t used = enqueues - dequeues;
        if (used > pool->config.slots || record->capacity != pool->config.slots ||
            record->count_after != used || record->op_seq != enqueues + dequeues ||
            record->enqueue_seq != sequence) return false;
        if (used > seen->max_count) seen->max_count = used;
    }
    return true;
}

static bool totals_match(const struct pool *pool, const struct replay *seen)
{
    const size_t machines = pool->config.printers;
    size_t documents = 0, pages = 0, expected_pages = 0;
    for (size_t m = 0; m < machines; ++m) {
        if (pool->printers[m].stops != 1) return false;
        documents += pool->printers[m].documents;
        pages += pool->printers[m].pages;
    }
    for (size_t i = 0; i < pool->job_count; ++i) expected_pages += (size_t)pool->jobs[i].pages;
    return documents == pool->job_count && seen->documents == documents &&
           pages == expected_pages && seen->pages == pages &&
           seen->stop_enqueued == machines && seen->stop_dequeued == machines &&
           pool->final_count == 0;
}

static int verify_trace(const struct pool *pool, struct replay *seen)
{
    size_t *rank = calloc(pool->job_count, sizeof(*rank));
    size_t *order = calloc(pool->job_count, sizeof(*order));
    bool *finished = calloc(pool->job_count, sizeof(*finished));
    int status = PC_RUNTIME_ERROR;
    if (rank == NULL || order == NULL || finished == NULL)
        fprintf(stderr, "printer pool: verification out of memory\n");
    else if (!replay_trace(pool, seen, rank, order, finished) || !totals_match(pool, seen))
        fprintf(stderr, "printer pool: trace verification failed\n");
    else
        status = PC_OK;
    free(finished);
    free(order);
    free(rank);
    return status;
}

static int print_event(FILE *output, const struct pool *pool, size_t index)
{
    const struct event *event = &pool->events[index];
    const struct pc_record *record = &event->record;
    if (fprintf(output, "t_ms=%" PRIu64 " event_seq=%zu event=%s",
                event->elapsed_ms, index + 1, event_labels[event->type].name) < 0) return PC_RUNTIME_ERROR;
    if (record->item.kind == ITEM_DATA && record->item.id < pool->job_count) {
        if (fprintf(output, " id=J%03" PRIu64 " user=U%02zu pages=%d", record->item.id + 1,
                    pool->jobs[record->item.id].user + 1, record->item.value) < 0) return PC_RUNTIME_ERROR;
    } else if (fputs(" id=- user=- pages=-", output) == EOF) {
        return PC_RUNTIME_ERROR;
    }
    if ((has_printer(event->type) ? fprintf(output, " printer=M%zu", event->printer + 1)
                                  : fprintf(output, " printer=-")) < 0) return PC_RUNTIME_ERROR;
    if (record->op_seq != 0 &&
        fprintf(output, " op_seq=%" PRIu64 " enqueue_seq=%" PRIu64 " count_after=%zu capacity=%zu",
                record->op_seq, record->enqueue_seq, record->count_after, record->capacity) < 0)
        return PC_RUNTIME_ERROR;
    return fprintf(output, " | %s\n", event_labels[event->type].label) < 0 ? PC_RUNTIME_ERROR : PC_OK;
}

static int print_result(FILE *output, const struct pool *pool, const struct replay *seen, int status)
{
    const struct pool_config *c = &pool->config;
    size_t count = atomic_load_explicit(&pool->event_count, memory_order_relaxed);
    if (fprintf(output, "config: users=%zu printers=%zu slots=%zu jobs=%zu max_pages=%d page_ms=%u "
                "gap_ms=%u seed=%" PRIu64 "\n", c->users, c->printers, c->slots, c->jobs_per_user,
                c->max_pages, c->page_ms, c->gap_ms, c->seed) < 0) return PC_RUNTIME_ERROR;
    for (size_t i = 0; i < count; ++i)
        if (print_event(output, pool, i) != PC_OK) return PC_RUNTIME_ERROR;
    if (fputs("printers(documents/pages/STOP):", output) == EOF) return PC_RUNTIME_ERROR;
    size_t documents = 0, pages = 0, stops = 0;
    for (size_t m = 0; m < pool->printers_created; ++m) {
        const struct printer_count *p = &pool->printers[m];
        if (fprintf(output, " M%zu=%zu/%zu/%zu", m + 1, p->documents, p->pages, p->stops) < 0)
            return PC_RUNTIME_ERROR;
        documents += p->documents;
        pages += p->pages;
        stops += p->stops;
    }
    if (fprintf(output, "\npool: documents=%zu pages=%zu final_count=%zu stop_dequeued=%zu "
                "created=%zuP/%zuC joined=%zuP/%zuC", documents, pages, pool->final_count, stops,
                pool->users_created, pool->printers_created, pool->users_joined,
                pool->printers_joined) < 0) return PC_RUNTIME_ERROR;
    /* Replay facts are complete only when the whole trace was accepted. */
    if (status == PC_OK &&
        fprintf(output, " max_count=%zu max_printing=%zu wait_slot=%zu wait_item=%zu overtakes=%zu",
                seen->max_count, seen->max_printing, seen->wait_slot, seen->wait_item,
                seen->overtakes) < 0) return PC_RUNTIME_ERROR;
    if (fprintf(output, " verification=%s run_status=%d\n", status == PC_OK ? "PASS" : "FAIL",
                status) < 0 || fflush(output) == EOF) return PC_RUNTIME_ERROR;
    return PC_OK;
}

/* SplitMix64: the same seed gives the same jobs on every machine. */
static uint64_t next_random(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9E3779B97F4A7C15));
    z = (z ^ (z >> 30)) * UINT64_C(0xBF58476D1CE4E5B9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94D049BB133111EB);
    return z ^ (z >> 31);
}

static void plan_jobs(struct pool *pool)
{
    uint64_t state = pool->config.seed;
    for (size_t i = 0; i < pool->job_count; ++i) {
        pool->jobs[i].user = i / pool->config.jobs_per_user;
        pool->jobs[i].pages = 1 + (int)(next_random(&state) % (uint64_t)pool->config.max_pages);
        pool->jobs[i].gap_ms = (unsigned int)(next_random(&state) % ((uint64_t)pool->config.gap_ms + 1));
    }
}

static bool config_valid(const struct pool_config *c)
{
    return c->users >= 1 && c->users <= POOL_MAX_THREADS &&
           c->printers >= 1 && c->printers <= POOL_MAX_THREADS &&
           c->slots >= 1 && c->slots <= POOL_MAX_SLOTS &&
           c->jobs_per_user >= 1 && c->jobs_per_user <= POOL_MAX_JOBS &&
           c->max_pages >= 1 && c->max_pages <= POOL_MAX_PAGES &&
           c->page_ms <= POOL_MAX_PAGE_MS && c->gap_ms <= POOL_MAX_GAP_MS && c->seed <= POOL_MAX_SEED;
}

struct pool_config printer_pool_default_config(void)
{
    return (struct pool_config){.users = 20, .printers = 5, .slots = 4, .jobs_per_user = 2,
                                .max_pages = 5, .page_ms = 50, .gap_ms = 0, .seed = 1};
}

int printer_pool_run(const struct pool_config *config, FILE *output)
{
    if (config == NULL || output == NULL || !config_valid(config)) return PC_CONFIG_ERROR;
    struct pool pool = {.config = *config, .job_count = config->users * config->jobs_per_user};
    /* DATA: two waits, ENQUEUE, DEQUEUE, START, DONE. STOP: two waits, two operations. */
    pool.event_capacity = 6 * pool.job_count + 4 * config->printers;
    atomic_init(&pool.event_count, 0);
    atomic_init(&pool.cancelled, false);
    pool.jobs = calloc(pool.job_count, sizeof(*pool.jobs));
    pool.events = calloc(pool.event_capacity, sizeof(*pool.events));
    pool.queue.slot_sequence = calloc(config->slots, sizeof(*pool.queue.slot_sequence));
    pool.queue.observer_context = &pool;
    pool.queue.record = capture_queue;
    pool.queue.waiting = capture_wait;

    struct replay seen = {0};
    bool initialized = false;
    int status = PC_RUNTIME_ERROR;
    if (pool.jobs == NULL || pool.events == NULL || pool.queue.slot_sequence == NULL) {
        fprintf(stderr, "printer pool: out of memory\n");
    } else if (clock_gettime(CLOCK_MONOTONIC, &pool.started_at) == -1) {
        fprintf(stderr, "printer pool: clock_gettime: %s\n", strerror(errno));
    } else {
        plan_jobs(&pool);
        status = pc_queue_init_buffer(&pool.queue, config->slots);
        if (status == PC_OK) status = pc_queue_init_semaphores(&pool.queue);
        initialized = status == PC_OK;
    }
    if (initialized) {
        status = run_workers(&pool);
        pool.final_count = pool.queue.buffer.count;
        if (status == PC_OK) status = verify_trace(&pool, &seen);
    }
    if (pc_queue_destroy(&pool.queue) != PC_OK) status = PC_RUNTIME_ERROR;
    if (initialized && print_result(output, &pool, &seen, status) != PC_OK) {
        fprintf(stderr, "printer pool: log output failed: %s\n", strerror(errno));
        status = PC_RUNTIME_ERROR;
    }
    free(pool.queue.slot_sequence);
    free(pool.events);
    free(pool.jobs);
    return status;
}

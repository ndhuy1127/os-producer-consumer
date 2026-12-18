#define _POSIX_C_SOURCE 200809L
#include "spsc_ring.h"

#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Each thread owns its counters; main reads them only after pthread_join. */
struct producer_state {
    struct spsc_ring *ring;
    uint64_t items;
    unsigned int delay_ms;
    uint64_t produced, full_waits;
    size_t max_used;
    int failed;
};

struct consumer_state {
    struct spsc_ring *ring;
    unsigned int delay_ms;
    uint64_t consumed, fifo_errors, value_errors, stops, empty_waits;
    size_t max_used;
    int failed;
};

static void sleep_ms(unsigned int milliseconds)
{
    if (milliseconds == 0) return;
    struct timespec remaining = {
        .tv_sec = (time_t)(milliseconds / 1000U),
        .tv_nsec = (long)(milliseconds % 1000U) * 1000000L
    };
    while (nanosleep(&remaining, &remaining) == -1 && errno == EINTR) {
    }
}

static int item_value(uint64_t id)
{
    return (int)(id % 1000U) + 1;
}

/* Busy-wait until the item fits. Returns 1 if the first attempt found the ring
 * full, 0 if not, -1 on an API error. sched_yield only gives the CPU away while
 * waiting; it is not a synchronization primitive. */
static int push_spin(struct spsc_ring *ring, struct item item, size_t *max_used)
{
    int waited = 0;
    for (;;) {
        size_t used = 0;
        int status = spsc_ring_try_push(ring, item, &used);
        if (used > *max_used) *max_used = used;
        if (status == SPSC_OK) return waited;
        if (status != SPSC_FULL) return -1;
        waited = 1;
        sched_yield();
    }
}

static void *producer_main(void *argument)
{
    struct producer_state *state = argument;
    for (uint64_t id = 0; id < state->items; ++id) {
        struct item item = {.kind = ITEM_DATA, .id = id, .value = item_value(id)};
        int waited = push_spin(state->ring, item, &state->max_used);
        if (waited < 0) {
            state->failed = 1;
            return NULL;
        }
        state->full_waits += (uint64_t)waited;
        ++state->produced;
        sleep_ms(state->delay_ms);
    }
    return NULL;
}

static void *consumer_main(void *argument)
{
    struct consumer_state *state = argument;
    uint64_t expected = 0;
    for (;;) {
        struct item item;
        size_t used = 0;
        int waited = 0;
        int status;
        while ((status = spsc_ring_try_pop(state->ring, &item, &used)) == SPSC_EMPTY) {
            waited = 1;
            sched_yield();
        }
        if (status != SPSC_OK) {
            state->failed = 1;
            return NULL;
        }
        state->empty_waits += (uint64_t)waited;
        if (used > state->max_used) state->max_used = used;
        if (item.kind == ITEM_STOP) {
            ++state->stops;
            return NULL;
        }
        if (item.id != expected) ++state->fifo_errors;
        if (item.value != item_value(item.id)) ++state->value_errors;
        expected = item.id + 1;
        ++state->consumed;
        sleep_ms(state->delay_ms);
    }
}

/* A failed join leaves a thread that may still use the ring, so freeing it
 * would be unsafe: stop the whole process, as pc_join_checked does. */
static void join_checked(pthread_t thread, const char *name)
{
    int error = pthread_join(thread, NULL);
    if (error != 0) {
        fprintf(stderr, "fatal: pthread_join %s: %s\n", name, strerror(error));
        fflush(stderr);
        _Exit(1);
    }
}

int spsc_run(const struct spsc_config *config, struct spsc_result *result)
{
    if (config == NULL || result == NULL || config->slots < SPSC_MIN_SLOTS ||
        config->slots > SPSC_MAX_SLOTS || config->items > SPSC_MAX_ITEMS ||
        config->producer_delay_ms > SPSC_MAX_DELAY_MS ||
        config->consumer_delay_ms > SPSC_MAX_DELAY_MS) {
        return 2;
    }
    *result = (struct spsc_result){0};

    struct spsc_ring ring = {0};
    int status = spsc_ring_init(&ring, config->slots);
    if (status != SPSC_OK) {
        fprintf(stderr, "spsc_ring_init: status %d\n", status);
        return 1;
    }

    struct producer_state producer = {
        .ring = &ring, .items = config->items, .delay_ms = config->producer_delay_ms
    };
    struct consumer_state consumer = {.ring = &ring, .delay_ms = config->consumer_delay_ms};
    pthread_t producer_thread, consumer_thread;
    int runtime_error = 0;

    int error = pthread_create(&consumer_thread, NULL, consumer_main, &consumer);
    if (error != 0) {
        fprintf(stderr, "pthread_create consumer: %s\n", strerror(error));
        spsc_ring_destroy(&ring);
        return 1;
    }
    ++result->threads_created;

    error = pthread_create(&producer_thread, NULL, producer_main, &producer);
    if (error != 0) {
        fprintf(stderr, "pthread_create producer: %s\n", strerror(error));
        runtime_error = 1;
    } else {
        ++result->threads_created;
        join_checked(producer_thread, "producer");
        ++result->threads_joined;
    }

    /* The producer has been joined (or never started), so main is now the only
     * thread that writes `in`: one producer at a time, as the ring requires. */
    size_t stop_used = 0;
    if (push_spin(&ring, (struct item){.kind = ITEM_STOP}, &stop_used) < 0) {
        fprintf(stderr, "spsc_ring_try_push STOP failed\n");
        runtime_error = 1;
    }
    join_checked(consumer_thread, "consumer");
    ++result->threads_joined;

    result->produced = producer.produced;
    result->full_waits = producer.full_waits;
    result->producer_max_used = producer.max_used;
    result->consumed = consumer.consumed;
    result->fifo_errors = consumer.fifo_errors;
    result->value_errors = consumer.value_errors;
    result->stops = consumer.stops;
    result->empty_waits = consumer.empty_waits;
    result->consumer_max_used = consumer.max_used;
    result->final_empty = atomic_load(&ring.in) == atomic_load(&ring.out);
    spsc_ring_destroy(&ring);

    if (producer.failed || consumer.failed) runtime_error = 1;
    result->verified = !runtime_error && result->produced == config->items &&
                       result->consumed == config->items && result->fifo_errors == 0 &&
                       result->value_errors == 0 && result->stops == 1 && result->final_empty &&
                       result->threads_created == 2 && result->threads_joined == 2;
    return runtime_error ? 1 : 0;
}

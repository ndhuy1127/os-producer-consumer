#ifndef OS_PC_SPSC_RING_H
#define OS_PC_SPSC_RING_H

#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include "item.h"

/* Ring for exactly ONE producer and ONE consumer, with no semaphore, no lock
 * and no count variable (the "N - 1" variant suggested at the midterm review).
 *
 * The array has `slots` cells but holds at most slots - 1 items: one cell is
 * always left empty so that
 *     empty: in == out
 *     full:  (in + 1) % slots == out
 * Only the producer writes `in`, only the consumer writes `out`; each side only
 * reads the other side's index, so no variable has two writers.
 *
 * Both indices are _Atomic: an index is stored with memory_order_release after
 * the cell has been written/read, and the other side's index is loaded with
 * memory_order_acquire before touching a cell. With plain size_t this would be
 * a data race, i.e. undefined behaviour in C11.
 *
 * Contract: init/destroy while no thread uses the ring. At any time one thread
 * calls try_push and one thread calls try_pop. Handing the producer role to
 * another thread (main sending STOP) needs a happens-before edge, e.g. main
 * calls try_push only after pthread_join on the producer.
 * Start with struct spsc_ring ring = {0}; never copy a live ring.
 */
struct spsc_ring {
    struct item *items;
    size_t slots;
    _Atomic size_t in;  /* next cell to write; written by the producer only */
    _Atomic size_t out; /* next cell to read; written by the consumer only */
};

enum spsc_status {
    SPSC_OK = 0,
    SPSC_INVALID_ARGUMENT,
    SPSC_FULL,
    SPSC_EMPTY,
    SPSC_SIZE_OVERFLOW,
    SPSC_NO_MEMORY,
    SPSC_ALREADY_INITIALIZED
};

#define SPSC_MIN_SLOTS ((size_t)2)
#define SPSC_MAX_SLOTS ((size_t)65536)

/* slots >= 2 because one cell always stays empty. Errors leave *ring unchanged. */
int spsc_ring_init(struct spsc_ring *ring, size_t slots);
/* Producer only. FULL once slots - 1 items are stored; errors change nothing.
 * used (may be NULL) receives the item count just before the call as seen by
 * the producer (the consumer may have removed items since). */
int spsc_ring_try_push(struct spsc_ring *ring, struct item item, size_t *used);
/* Consumer only. EMPTY when in == out; errors leave the ring and *out unchanged.
 * used (may be NULL) receives the item count just before the call as seen by
 * the consumer (the producer may have added items since). */
int spsc_ring_try_pop(struct spsc_ring *ring, struct item *out, size_t *used);
/* Accepts NULL, zero or destroyed rings; safe to repeat. */
void spsc_ring_destroy(struct spsc_ring *ring);

/* One 1-producer/1-consumer run on the N - 1 ring: both sides busy-wait
 * (sched_yield), main sends one STOP after joining the producer, and the run
 * verifies itself after both threads are joined. */
#define SPSC_MAX_ITEMS UINT64_C(10000000)
#define SPSC_MAX_DELAY_MS 1000u

struct spsc_config {
    size_t slots;
    uint64_t items;
    unsigned int producer_delay_ms;
    unsigned int consumer_delay_ms;
};

struct spsc_result {
    uint64_t produced;        /* DATA pushed by the producer */
    uint64_t consumed;        /* DATA popped by the consumer */
    uint64_t fifo_errors;     /* popped id differs from the next expected id */
    uint64_t value_errors;    /* value differs from id % 1000 + 1 */
    uint64_t stops;           /* STOP items received by the consumer */
    uint64_t full_waits;      /* items whose first push attempt found the ring full */
    uint64_t empty_waits;     /* pops whose first attempt found the ring empty */
    size_t producer_max_used; /* largest count the producer saw; slots - 1 once full */
    size_t consumer_max_used; /* largest count the consumer saw just before a pop */
    int final_empty;          /* in == out after every thread was joined */
    int threads_created, threads_joined;
    int verified;
};

/* Returns 0 when the run finished (check result->verified), 1 on a runtime
 * error, 2 on an invalid configuration. */
int spsc_run(const struct spsc_config *config, struct spsc_result *result);

#endif

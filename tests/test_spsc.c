/* Tests for the N - 1 ring (one producer, one consumer, no semaphore).
 *
 *     ./bin/spsc-test [sequential|threads|all]      (default all)
 *
 * The sequential cases pin down the N - 1 rule: a ring of N cells reports FULL
 * after N - 1 pushes and still tells full from empty with in/out only.
 * The thread cases run spsc_run and check data, FIFO, STOP and joins.
 * bin/spsc-fault-test links the same cases against a ring built with
 * SPSC_FAULT_ALL_SLOTS (tries to use all N cells without count); the
 * sequential cases must FAIL there, which shows they can detect the defect.
 */
#include "spsc_ring.h"

#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static int failures;

#define CHECK(expression) do { \
    if (!(expression)) { \
        fprintf(stderr, "FAIL %s:%d: %s\n", __func__, __LINE__, #expression); \
        ++failures; \
    } \
} while (0)

static struct item data(uint64_t id)
{
    return (struct item){.kind = ITEM_DATA, .id = id, .value = (int)(id % 1000U) + 1};
}

static size_t index_in(struct spsc_ring *ring)
{
    return atomic_load(&ring->in);
}

static size_t index_out(struct spsc_ring *ring)
{
    return atomic_load(&ring->out);
}

static void test_init_rejects_bad_arguments(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(NULL, 4) == SPSC_INVALID_ARGUMENT);
    CHECK(spsc_ring_init(&ring, 0) == SPSC_INVALID_ARGUMENT);
    CHECK(spsc_ring_init(&ring, 1) == SPSC_INVALID_ARGUMENT); /* N = 1 leaves 0 usable cells */
    CHECK(ring.items == NULL && ring.slots == 0);
    CHECK(spsc_ring_init(&ring, SIZE_MAX / sizeof(struct item) + 1) == SPSC_SIZE_OVERFLOW);
    CHECK(spsc_ring_init(&ring, 2) == SPSC_OK);
    CHECK(spsc_ring_init(&ring, 2) == SPSC_ALREADY_INITIALIZED);
    CHECK(ring.slots == 2);
    spsc_ring_destroy(&ring);
}

static void test_new_ring_is_empty(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, 4) == SPSC_OK);
    struct item out = data(77);
    size_t used = 99;
    CHECK(spsc_ring_try_pop(&ring, &out, &used) == SPSC_EMPTY);
    CHECK(used == 0);
    CHECK(out.id == 77); /* unchanged on EMPTY */
    CHECK(index_in(&ring) == 0 && index_out(&ring) == 0);
    spsc_ring_destroy(&ring);
}

/* The N - 1 rule itself: 4 cells, 3 items, then FULL with one cell still empty. */
static void test_full_at_slots_minus_one(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, 4) == SPSC_OK);
    for (uint64_t id = 0; id < 3; ++id) {
        size_t used = 99;
        CHECK(spsc_ring_try_push(&ring, data(id), &used) == SPSC_OK);
        CHECK(used == id);
    }
    size_t used = 0;
    CHECK(spsc_ring_try_push(&ring, data(3), &used) == SPSC_FULL);
    CHECK(used == 3);
    CHECK(index_in(&ring) == 3 && index_out(&ring) == 0); /* (in + 1) % 4 == out */
    CHECK(index_in(&ring) != index_out(&ring));          /* full is not mistaken for empty */

    for (uint64_t id = 0; id < 3; ++id) {
        struct item out;
        CHECK(spsc_ring_try_pop(&ring, &out, &used) == SPSC_OK);
        CHECK(out.kind == ITEM_DATA && out.id == id && out.value == data(id).value);
        CHECK(used == 3 - id);
    }
    struct item out;
    CHECK(spsc_ring_try_pop(&ring, &out, &used) == SPSC_EMPTY);
    CHECK(index_in(&ring) == index_out(&ring));
    spsc_ring_destroy(&ring);
}

static void test_two_slots_hold_one_item(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, 2) == SPSC_OK);
    struct item out;
    for (uint64_t round = 0; round < 5; ++round) {
        CHECK(spsc_ring_try_push(&ring, data(round), NULL) == SPSC_OK);
        CHECK(spsc_ring_try_push(&ring, data(100 + round), NULL) == SPSC_FULL);
        CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_OK);
        CHECK(out.id == round);
        CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_EMPTY);
    }
    spsc_ring_destroy(&ring);
}

/* Fill to N - 1, free one cell, refill: the freed cell is reused and FIFO holds. */
static void test_reuse_after_pop_when_full(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, 4) == SPSC_OK);
    for (uint64_t id = 0; id < 3; ++id) CHECK(spsc_ring_try_push(&ring, data(id), NULL) == SPSC_OK);
    struct item out;
    CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_OK && out.id == 0);
    CHECK(spsc_ring_try_push(&ring, data(3), NULL) == SPSC_OK);
    CHECK(spsc_ring_try_push(&ring, data(4), NULL) == SPSC_FULL);
    for (uint64_t id = 1; id <= 3; ++id) {
        CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_OK);
        CHECK(out.id == id);
    }
    CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_EMPTY);
    spsc_ring_destroy(&ring);
}

/* Many laps with a reference queue: indices wrap, FIFO and occupancy stay exact. */
static void test_wrap_around_against_reference(void)
{
    enum { SLOTS = 3, STEPS = 600 };
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, SLOTS) == SPSC_OK);
    uint64_t reference[STEPS];
    size_t head = 0, tail = 0;
    uint64_t next_id = 0;
    unsigned int pattern = 12345u;
    for (int step = 0; step < STEPS; ++step) {
        pattern = pattern * 1103515245u + 12345u; /* fixed pseudo-random push/pop mix */
        size_t used = 99;
        if ((pattern >> 16) & 1u) {
            int status = spsc_ring_try_push(&ring, data(next_id), &used);
            CHECK(used == tail - head);
            if (tail - head == SLOTS - 1) {
                CHECK(status == SPSC_FULL);
            } else {
                CHECK(status == SPSC_OK);
                reference[tail++] = next_id++;
            }
        } else {
            struct item out;
            int status = spsc_ring_try_pop(&ring, &out, &used);
            CHECK(used == tail - head);
            if (tail == head) {
                CHECK(status == SPSC_EMPTY);
            } else {
                CHECK(status == SPSC_OK);
                CHECK(out.id == reference[head]);
                ++head;
            }
        }
        CHECK(index_in(&ring) < SLOTS && index_out(&ring) < SLOTS);
    }
    CHECK(next_id > 3 * SLOTS); /* the indices really wrapped several times */
    spsc_ring_destroy(&ring);
}

static void test_stop_and_invalid_items(void)
{
    struct spsc_ring ring = {0};
    CHECK(spsc_ring_init(&ring, 3) == SPSC_OK);
    struct item bad = data(1);
    bad.kind = (enum item_kind)99;
    CHECK(spsc_ring_try_push(&ring, bad, NULL) == SPSC_INVALID_ARGUMENT);
    CHECK(index_in(&ring) == 0);
    CHECK(spsc_ring_try_push(&ring, (struct item){.kind = ITEM_STOP}, NULL) == SPSC_OK);
    struct item out;
    CHECK(spsc_ring_try_pop(&ring, NULL, NULL) == SPSC_INVALID_ARGUMENT);
    CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_OK && out.kind == ITEM_STOP);
    spsc_ring_destroy(&ring);
}

static void test_destroy_is_idempotent(void)
{
    struct spsc_ring ring = {0};
    spsc_ring_destroy(NULL);
    spsc_ring_destroy(&ring);
    CHECK(spsc_ring_init(&ring, 4) == SPSC_OK);
    spsc_ring_destroy(&ring);
    spsc_ring_destroy(&ring);
    CHECK(ring.items == NULL && ring.slots == 0);
    struct item out;
    CHECK(spsc_ring_try_push(&ring, data(0), NULL) == SPSC_INVALID_ARGUMENT);
    CHECK(spsc_ring_try_pop(&ring, &out, NULL) == SPSC_INVALID_ARGUMENT);
    CHECK(spsc_ring_init(&ring, 4) == SPSC_OK); /* a destroyed ring can be reused */
    spsc_ring_destroy(&ring);
}

static int run_case(const char *name, struct spsc_config config, struct spsc_result *result)
{
    int status = spsc_run(&config, result);
    int ok = status == 0 && result->verified;
    printf("%s %s: slots=%zu items=%" PRIu64 " Dp=%u Dc=%u consumed=%" PRIu64 " fifo_errors=%" PRIu64
           " stop=%" PRIu64 " producer_max_used=%zu consumer_max_used=%zu full_waits=%" PRIu64
           " empty_waits=%" PRIu64 "\n",
           ok ? "PASS" : "FAIL", name, config.slots, config.items, config.producer_delay_ms,
           config.consumer_delay_ms, result->consumed, result->fifo_errors, result->stops,
           result->producer_max_used, result->consumer_max_used, result->full_waits, result->empty_waits);
    if (!ok) ++failures;
    return ok;
}

static void test_threads(void)
{
    static const size_t sizes[] = {2, 3, 4, 16, 1024};
    struct spsc_result result;
    for (size_t index = 0; index < sizeof(sizes) / sizeof(sizes[0]); ++index) {
        char name[32];
        snprintf(name, sizeof(name), "fast-%zu", sizes[index]);
        run_case(name, (struct spsc_config){.slots = sizes[index], .items = 200000}, &result);
    }

    /* Slow consumer: the producer must really meet a full ring of N - 1 items. */
    if (run_case("slow-consumer", (struct spsc_config){.slots = 4, .items = 30, .consumer_delay_ms = 2},
                 &result)) {
        CHECK(result.full_waits > 0);
        CHECK(result.producer_max_used == 3);
    }
    /* Slow producer: the consumer must really meet an empty ring. */
    if (run_case("slow-producer", (struct spsc_config){.slots = 4, .items = 20, .producer_delay_ms = 2},
                 &result)) {
        CHECK(result.empty_waits > 0);
    }
    /* No DATA: the consumer waits on an empty ring until main's STOP. */
    if (run_case("no-data", (struct spsc_config){.slots = 2, .items = 0}, &result)) {
        CHECK(result.consumed == 0 && result.stops == 1);
    }
    /* Configurations outside the limits are refused before any thread starts. */
    CHECK(spsc_run(&(struct spsc_config){.slots = 1, .items = 1}, &result) == 2);
    CHECK(spsc_run(&(struct spsc_config){.slots = SPSC_MAX_SLOTS + 1, .items = 1}, &result) == 2);
    CHECK(spsc_run(&(struct spsc_config){.slots = 4, .items = SPSC_MAX_ITEMS + 1}, &result) == 2);
    CHECK(spsc_run(&(struct spsc_config){.slots = 4, .consumer_delay_ms = SPSC_MAX_DELAY_MS + 1},
                   &result) == 2);
    CHECK(spsc_run(NULL, &result) == 2);
}

static void test_sequential(void)
{
    test_init_rejects_bad_arguments();
    test_new_ring_is_empty();
    test_full_at_slots_minus_one();
    test_two_slots_hold_one_item();
    test_reuse_after_pop_when_full();
    test_wrap_around_against_reference();
    test_stop_and_invalid_items();
    test_destroy_is_idempotent();
    printf("%s sequential: 8 cases\n", failures == 0 ? "PASS" : "FAIL");
}

int main(int argc, char **argv)
{
    const char *mode = argc > 1 ? argv[1] : "all";
    int sequential = strcmp(mode, "sequential") == 0 || strcmp(mode, "all") == 0;
    int threads = strcmp(mode, "threads") == 0 || strcmp(mode, "all") == 0;
    if (!sequential && !threads) {
        fprintf(stderr, "usage: %s [sequential|threads|all]\n", argv[0]);
        return 2;
    }
    if (sequential) test_sequential();
    if (threads) test_threads();
    printf("SPSC tests: %s (%d failed checks)\n", failures == 0 ? "PASS" : "FAIL", failures);
    return failures == 0 ? 0 : 1;
}

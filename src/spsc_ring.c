#include "spsc_ring.h"

#include <stdlib.h>

static int is_live(const struct spsc_ring *ring)
{
    return ring != NULL && ring->items != NULL && ring->slots >= SPSC_MIN_SLOTS;
}

int spsc_ring_init(struct spsc_ring *ring, size_t slots)
{
    if (ring == NULL || slots < SPSC_MIN_SLOTS) {
        return SPSC_INVALID_ARGUMENT;
    }
    if (ring->items != NULL || ring->slots != 0) {
        return SPSC_ALREADY_INITIALIZED;
    }
    if (slots > SIZE_MAX / sizeof(struct item)) {
        return SPSC_SIZE_OVERFLOW;
    }

    struct item *items = malloc(slots * sizeof(*items));
    if (items == NULL) {
        return SPSC_NO_MEMORY;
    }

    ring->items = items;
    ring->slots = slots;
    atomic_init(&ring->in, 0);
    atomic_init(&ring->out, 0);
    return SPSC_OK;
}

int spsc_ring_try_push(struct spsc_ring *ring, struct item item, size_t *used)
{
    if (!is_live(ring) || (item.kind != ITEM_DATA && item.kind != ITEM_STOP)) {
        return SPSC_INVALID_ARGUMENT;
    }

    /* Only this side writes `in`, so a relaxed load returns our own last store. */
    size_t in = atomic_load_explicit(&ring->in, memory_order_relaxed);
    /* Acquire: the consumer has finished reading every cell before `out`. */
    size_t out = atomic_load_explicit(&ring->out, memory_order_acquire);
    size_t next = (in + 1) % ring->slots;
    size_t count = (in + ring->slots - out) % ring->slots;
    if (used != NULL) {
        *used = count;
    }

#ifdef SPSC_FAULT_ALL_SLOTS
    /* Deliberately broken control build: try to use all N cells without a
     * count variable, so "full" means count == N. With N items in == out and
     * count computes to 0: a full ring looks empty and items are overwritten. */
    if (count == ring->slots) {
        return SPSC_FULL;
    }
#else
    if (next == out) {
        return SPSC_FULL; /* slots - 1 items: the last free cell stays empty */
    }
#endif

    ring->items[in] = item;
    /* Release: the item is written before the consumer can see the new `in`. */
    atomic_store_explicit(&ring->in, next, memory_order_release);
    return SPSC_OK;
}

int spsc_ring_try_pop(struct spsc_ring *ring, struct item *out, size_t *used)
{
    if (!is_live(ring) || out == NULL) {
        return SPSC_INVALID_ARGUMENT;
    }

    size_t head = atomic_load_explicit(&ring->out, memory_order_relaxed);
    /* Acquire: every cell before `in` has been fully written by the producer. */
    size_t in = atomic_load_explicit(&ring->in, memory_order_acquire);
    size_t count = (in + ring->slots - head) % ring->slots;
    if (used != NULL) {
        *used = count;
    }
    if (count == 0) {
        return SPSC_EMPTY;
    }

    *out = ring->items[head];
    /* Release: the cell is read before the producer may reuse it. */
    atomic_store_explicit(&ring->out, (head + 1) % ring->slots, memory_order_release);
    return SPSC_OK;
}

void spsc_ring_destroy(struct spsc_ring *ring)
{
    if (ring != NULL) {
        free(ring->items);
        ring->items = NULL;
        ring->slots = 0;
        atomic_init(&ring->in, 0);
        atomic_init(&ring->out, 0);
    }
}

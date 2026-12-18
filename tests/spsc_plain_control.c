/* Deliberately broken control for the N - 1 ring: the textbook pseudo-code
 * translated literally, with in/out as plain size_t instead of C11 atomics.
 *
 *     while (((in + 1) % N) == out) ;   buffer[in] = x;   in = (in + 1) % N;
 *     while (in == out) ;               x = buffer[out];  out = (out + 1) % N;
 *
 * Both threads access in/out without synchronization: a data race, undefined
 * behaviour in C11. ThreadSanitizer must report it; with -O2 the compiler may
 * also keep in/out in registers so a waiting loop never sees the other thread's
 * update. scripts/validate_spsc.py builds and runs it; it is not part of any
 * product binary. Exit status 0 only if every item arrived in order.
 */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

enum { SLOTS = 4 };

static long buffer[SLOTS];
static size_t in, out; /* BUG on purpose: shared, written by one thread, read by the other */
static long items = 1000000;
static long errors;

static void *producer(void *argument)
{
    (void)argument;
    for (long value = 0; value <= items; ++value) { /* value == items is the STOP */
        while (((in + 1) % SLOTS) == out) {
        }
        buffer[in] = value;
        in = (in + 1) % SLOTS;
    }
    return NULL;
}

static void *consumer(void *argument)
{
    (void)argument;
    for (long expected = 0;; ++expected) {
        while (in == out) {
        }
        long value = buffer[out];
        out = (out + 1) % SLOTS;
        if (value != expected) ++errors;
        if (value >= items) return NULL;
    }
}

int main(int argc, char **argv)
{
    if (argc > 1) items = strtol(argv[1], NULL, 10);
    pthread_t producer_thread, consumer_thread;
    if (pthread_create(&consumer_thread, NULL, consumer, NULL) != 0 ||
        pthread_create(&producer_thread, NULL, producer, NULL) != 0) {
        fprintf(stderr, "pthread_create failed\n");
        return 1;
    }
    pthread_join(producer_thread, NULL);
    pthread_join(consumer_thread, NULL);
    printf("plain-control: slots=%d items=%ld errors=%ld\n", SLOTS, items, errors);
    return errors == 0 ? 0 : 1;
}

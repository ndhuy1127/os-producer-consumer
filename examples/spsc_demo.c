/* 1 producer / 1 consumer on the N - 1 ring: no semaphore, no lock, no count.
 *
 *     make spsc-demo
 *     ./bin/spsc-demo --slots 4 --items 100000
 *     ./bin/spsc-demo --slots 4 --items 30 --consumer-delay-ms 5
 *
 * Exit status: 0 verified, 1 runtime error or failed verification, 2 bad arguments.
 */
#include "spsc_ring.h"

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void usage(FILE *stream)
{
    fprintf(stream,
            "Usage: spsc-demo [--slots N] [--items K] [--producer-delay-ms D] [--consumer-delay-ms D]\n"
            "  1 producer, 1 consumer, ring of N cells holding at most N - 1 items.\n"
            "  No semaphore, no lock, no count: in/out are C11 atomics, waiting is a busy loop.\n"
            "  --slots N              2..%zu (default 4)\n"
            "  --items K              0..%" PRIu64 " DATA items (default 100000)\n"
            "  --producer-delay-ms D  0..%u ms after each push (default 0)\n"
            "  --consumer-delay-ms D  0..%u ms after each pop (default 0)\n",
            SPSC_MAX_SLOTS, SPSC_MAX_ITEMS, SPSC_MAX_DELAY_MS, SPSC_MAX_DELAY_MS);
}

static int parse_number(const char *text, uint64_t max, uint64_t *value)
{
    if (text == NULL || text[0] < '0' || text[0] > '9') return 0;
    char *end = NULL;
    errno = 0;
    unsigned long long parsed = strtoull(text, &end, 10);
    if (errno != 0 || *end != '\0' || parsed > max) return 0;
    *value = (uint64_t)parsed;
    return 1;
}

int main(int argc, char **argv)
{
    struct spsc_config config = {.slots = 4, .items = 100000};
    for (int index = 1; index < argc; ++index) {
        const char *flag = argv[index];
        if (strcmp(flag, "--help") == 0) {
            usage(stdout);
            return 0;
        }
        const char *value = index + 1 < argc ? argv[index + 1] : NULL;
        uint64_t number = 0;
        int ok = 0;
        if (strcmp(flag, "--slots") == 0) {
            ok = parse_number(value, SPSC_MAX_SLOTS, &number) && number >= SPSC_MIN_SLOTS;
            config.slots = (size_t)number;
        } else if (strcmp(flag, "--items") == 0) {
            ok = parse_number(value, SPSC_MAX_ITEMS, &number);
            config.items = number;
        } else if (strcmp(flag, "--producer-delay-ms") == 0) {
            ok = parse_number(value, SPSC_MAX_DELAY_MS, &number);
            config.producer_delay_ms = (unsigned int)number;
        } else if (strcmp(flag, "--consumer-delay-ms") == 0) {
            ok = parse_number(value, SPSC_MAX_DELAY_MS, &number);
            config.consumer_delay_ms = (unsigned int)number;
        }
        if (!ok) {
            fprintf(stderr, "spsc-demo: invalid argument near '%s'\n", flag);
            usage(stderr);
            return 2;
        }
        ++index;
    }

    struct spsc_result result;
    int status = spsc_run(&config, &result);
    if (status == 2) {
        usage(stderr);
        return 2;
    }
    if (status != 0) {
        fprintf(stderr, "spsc-demo: runtime error\n");
        return 1;
    }

    printf("config: slots=%zu usable=%zu items=%" PRIu64 " producer_delay_ms=%u consumer_delay_ms=%u "
           "producers=1 consumers=1 semaphores=0 locks=0\n",
           config.slots, config.slots - 1, config.items, config.producer_delay_ms,
           config.consumer_delay_ms);
    printf("data: produced=%" PRIu64 " consumed=%" PRIu64 " fifo_errors=%" PRIu64
           " value_errors=%" PRIu64 " stop=%" PRIu64 "\n",
           result.produced, result.consumed, result.fifo_errors, result.value_errors, result.stops);
    printf("ring: producer_max_used=%zu consumer_max_used=%zu usable=%zu full_waits=%" PRIu64
           " empty_waits=%" PRIu64 " final_empty=%d\n",
           result.producer_max_used, result.consumer_max_used, config.slots - 1, result.full_waits,
           result.empty_waits, result.final_empty);
    printf("threads: created=%d joined=%d\n", result.threads_created, result.threads_joined);
    printf("verification=%s\n", result.verified ? "PASS" : "FAIL");
    return result.verified ? 0 : 1;
}

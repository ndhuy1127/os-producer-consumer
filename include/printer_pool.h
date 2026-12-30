#ifndef OS_PC_PRINTER_POOL_H
#define OS_PC_PRINTER_POOL_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "pc.h"

/* Limits shared by the CLI parser and printer_pool_run. */
#define POOL_MAX_THREADS PC_MAX_WORKERS /* Per kind: users and printers. */
#define POOL_MAX_SLOTS 1024
#define POOL_MAX_JOBS 50      /* Jobs per user. */
#define POOL_MAX_PAGES 50     /* Pages per job. */
#define POOL_MAX_PAGE_MS 1000
#define POOL_MAX_GAP_MS 5000
#define POOL_MAX_SEED 1000000

struct pool_config {
    size_t users, printers, slots, jobs_per_user;
    int max_pages;          /* Each job has 1..max_pages pages. */
    unsigned int page_ms;   /* Simulated printing time of one page. */
    unsigned int gap_ms;    /* Each user pauses 0..gap_ms before each job. */
    uint64_t seed;          /* Fixes page counts and pauses, not scheduling. */
};

struct pool_config printer_pool_default_config(void);

/* Any number of users and printers sharing one bounded queue. All threads run
 * freely: only the empty/full/guard semaphores of pc_queue coordinate them.
 * The trace is verified and written to output after joining every worker.
 * Return a pc_status value. The caller retains ownership of output. */
int printer_pool_run(const struct pool_config *config, FILE *output);

#endif

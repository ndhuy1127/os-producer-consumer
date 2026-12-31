#ifndef OS_PC_PRINTER_DEMO_H
#define OS_PC_PRINTER_DEMO_H

#include <stdio.h>

/* PRINTER_CUSTOM is not a scenario of printer_demo_run: main sends it to
 * printer_pool_run (printer_pool.h). */
enum printer_scenario {
    PRINTER_NONE, PRINTER_ONE, PRINTER_EMPTY, PRINTER_FULL, PRINTER_FREE, PRINTER_CUSTOM
};

/* Run a finite demo and write the captured trace after joining every worker.
 * one/empty/full follow scripted milestones so the trace is reproducible.
 * free starts all three senders at once without milestones: the order among
 * senders depends on the scheduler, and only the queue semaphores coordinate.
 * Return a pc_status value. The caller retains ownership of output. */
int printer_demo_run(enum printer_scenario scenario, FILE *output);

#endif

#ifndef OS_PC_PRINTER_DEMO_H
#define OS_PC_PRINTER_DEMO_H

#include <stdio.h>

enum printer_scenario { PRINTER_NONE, PRINTER_ONE, PRINTER_EMPTY, PRINTER_FULL };

/* Run a finite demo and write the captured trace after joining every worker.
 * Return a pc_status value. The caller retains ownership of output. */
int printer_demo_run(enum printer_scenario scenario, FILE *output);

#endif

/**
 * @file bugs.c
 * Intentionally questionable patterns for security / lint tools (Flawfinder, RATS, etc.).
 */

#include "bugs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void demo_strcpy_risky(void) {
    char buf[8];
    /* Fits buf at runtime, but Flawfinder/RATS still flag strcpy. */
    strcpy(buf, "1234567");
}

void demo_sprintf_overflow_risk(void) {
    char tiny[4];
    /* Classic overflow risk — do not execute this binary expecting safety. */
    sprintf(tiny, "%d", 123456);
}

void demo_system_call(void) {
    /* RATS / Flawfinder typically warn on system(). */
    (void)system("true");
}

void demo_scanf_no_width(void) {
    char stack_buf[16];
    /* Cppcheck: scanf %s without width limit. */
    (void)scanf("%s", stack_buf);
}

int crash_null_deref_demo(void) {
    int *p = NULL;
    return *p;
}

int crash_div_by_zero_demo(int x) {
    return 100 / (x - x);
}

void run_bug_demos(void) {
    demo_strcpy_risky();
    demo_system_call();
    /* Do not call sprintf overflow, scanf, or crash helpers at runtime. */
}

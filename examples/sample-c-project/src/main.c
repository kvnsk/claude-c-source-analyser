/**
 * @file main.c
 * Demo entry: compiler warnings + driver for “safe” bug demos.
 */

#include "bugs.h"
#include "doc_api.h"
#include "helper.h"

/* Definitions for doc_api.h (Doxygen + compiler see this TU). */
int demo_add_misdocumented(int x, int y) {
    return x + y;
}

void totally_undocumented_api(int n) {
    (void)n;
}

void void_with_return_tag(void) {
}

static void demo_unused_parameter(int channel) {
    /* -Wunused-parameter: channel is never referenced. */
    (void)0;
}

int main(int argc, char **argv) {
    unsigned u = 10U;
    int s = -1;
    int never_read = 42;
    int (*volatile fp_null)(void);
    int (*volatile fp_div)(int);

    (void)argv;

    /* -Wsign-compare: do not cast — mixed signed vs unsigned. */
    if (s < u) {
        (void)0;
    }

    demo_unused_parameter(0);

    (void)demo_add_misdocumented(1, 2);
    (void)totally_undocumented_api(0);
    void_with_return_tag();

    run_bug_demos();
    (void)open_devnull_leak();
    helper_leak_fopen_local();

    /* Keep UB demos in the binary for analyzers; never invoke. */
    fp_null = crash_null_deref_demo;
    fp_div = crash_div_by_zero_demo;
    (void)fp_null;
    (void)fp_div;

    return helper();
}

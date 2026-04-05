#include "helper.h"
#include <stdlib.h>

int helper(void) {
    int *p = NULL;
    /* Cppcheck: comparison is always true when p is NULL. */
    if (p == NULL) {
        return 0;
    }
    return *p;
}

FILE *open_devnull_leak(void) {
    FILE *f = fopen("/dev/null", "r");
    /* No fclose — resource leak (Cppcheck). */
    return f;
}

void helper_leak_fopen_local(void) {
    FILE *f = fopen("/dev/null", "r");
    (void)f;
    /* Missing fclose — resourceLeak when analyzed in this file. */
}

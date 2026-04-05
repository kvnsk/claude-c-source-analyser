#ifndef HELPER_H
#define HELPER_H

#include <stdio.h>

int helper(void);

/**
 * @brief Returns an opened FILE* that callers often forget to fclose (Cppcheck).
 */
FILE *open_devnull_leak(void);

/** Opens /dev/null and drops the handle — resource leak in this TU. */
void helper_leak_fopen_local(void);

#endif

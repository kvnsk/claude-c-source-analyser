#ifndef BUGS_H
#define BUGS_H

/**
 * Run “safe” demos (shell / short string ops). Does not call UB-only helpers.
 */
void run_bug_demos(void);

/* Declared so analyzers see them; some are intentionally not called from main. */
void demo_strcpy_risky(void);
void demo_sprintf_overflow_risk(void);
void demo_system_call(void);
void demo_scanf_no_width(void);

/**
 * Unconditional null dereference — for Clang / Cppcheck / Splint only.
 * Do not call from a real program.
 */
int crash_null_deref_demo(void);

/**
 * Division by zero — static analyzer fodder. Do not call.
 */
int crash_div_by_zero_demo(int x);

#endif

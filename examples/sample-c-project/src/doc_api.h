/**
 * @file doc_api.h
 * @brief Demo header for Doxygen warnings (undocumented items, bad @param, bad @return).
 */

#ifndef DOC_API_H
#define DOC_API_H

/* Undocumented typedef — WARN_IF_UNDOCUMENTED */
typedef unsigned demo_flags_t;

/**
 * @brief Documents only @a x; @a y is missing (WARN_NO_PARAMDOC).
 * @param x first operand
 */
int demo_add_misdocumented(int x, int y);

/**
 * No brief, no details — should trigger undocumented warnings.
 */
void totally_undocumented_api(int n);

/**
 * @brief Claims a return value on a void function (WARN_IF_DOC_ERROR).
 * @return Always succeeds (invalid for void).
 */
void void_with_return_tag(void);

#endif

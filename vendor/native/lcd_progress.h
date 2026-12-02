#pragma once

/* Waveshare LCD calls run from the serial task, outside native ISA replay. */
void lcd_progress_init(void);
void lcd_progress_update(const char *status, const char *operation,
                         unsigned groups_done, unsigned groups_total,
                         unsigned passed, unsigned failed, unsigned cases_total);
void lcd_progress_sampling(unsigned completed, unsigned total);

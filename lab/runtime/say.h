// say.h: how every program of this folder reports, so that run.py can read all of them.
//   ok   NAME           the answer is what the source next to it says (a standard, Apple's documentation, or XNU's own published source)
//   BAD  NAME what came the answer is another one
//   note NAME value     a fact without a judgement (a duration, a count, an answer that only a real Mac can judge)
//   END                 the last line. A program that ends without it crashed or was stopped: that is a failure too, never a pass.
#pragma once
#include <errno.h>
#include <mach/mach_time.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static __attribute__((unused)) void ok_(const char *name) { printf("ok   %s\n", name); fflush(stdout); }
static __attribute__((unused, format(printf, 2, 3))) void bad(const char *name, const char *f, ...) { va_list a; va_start(a, f); printf("BAD  %s ", name); vprintf(f, a); va_end(a); puts(""); fflush(stdout); }
static __attribute__((unused, format(printf, 2, 3))) void note(const char *name, const char *f, ...) { va_list a; va_start(a, f); printf("note %s ", name); vprintf(f, a); va_end(a); puts(""); fflush(stdout); }
#define CHECK(name, right, ...) do { if (right) ok_(name); else bad(name, __VA_ARGS__); } while (0)
static __attribute__((unused)) double seconds(void) { static mach_timebase_info_data_t t; if (!t.denom) mach_timebase_info(&t); return (double)mach_absolute_time() * t.numer / t.denom / 1e9; }
static __attribute__((unused)) double budget(double usual) { const char *s = getenv("SECONDS_EACH"); return s ? atof(s) : usual; }  // how long one stress test goes on
#define END() do { puts("END"); fflush(stdout); } while (0)

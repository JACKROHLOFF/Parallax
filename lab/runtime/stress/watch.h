// watch.h: the watchdog of the stress programs, beside ../say.h. Every worker has a seat with a name and a pulse. A seat
// without a pulse for 20 s is a hang, also while all the others go on: that is how a single lost wake-up shows.
// HANG_STAY=1 in the environment: stop there instead of ending, for gdb.   LIMIT=n: another limit than 20 s.   START_AFTER=n: seconds until the work
// begins, to attach a debugger.   CRASH_TRACE=1: a crash prints its call stack.
#pragma once
#include "say.h"
#include <execinfo.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdbool.h>
#define SEATS 128
static struct { _Atomic(const char *) at; atomic_ulong pulse; unsigned long seen; double since; } seat[SEATS];
static __attribute__((unused)) int sit(const char *stage) { for (int i = 0; i < SEATS; i++) { const char *none = NULL; if (atomic_compare_exchange_strong(&seat[i].at, &none, stage)) { atomic_fetch_add(&seat[i].pulse, 1); return i; } } printf("BAD  seats all taken\n"); fflush(stdout); _exit(4); }
static __attribute__((unused)) void at(int s, const char *stage) { atomic_store(&seat[s].at, stage); atomic_fetch_add(&seat[s].pulse, 1); }
static __attribute__((unused)) void rise(int s) { atomic_store(&seat[s].at, NULL); }
static void raw(const char *t) { write(1, t, strlen(t)); } // not printf(): the hang may be about the locks that it takes
static void *watching(void *_) {
    bool stay = getenv("HANG_STAY");
    double limit = getenv("LIMIT") ? atof(getenv("LIMIT")) : 20;
    for (;;) {
        usleep(500000);
        double now = seconds(); int stuck = 0;
        for (int i = 0; i < SEATS; i++) {
            const char *a = atomic_load(&seat[i].at); unsigned long p = atomic_load(&seat[i].pulse);
            if (!a || p != seat[i].seen || !seat[i].since) { seat[i].seen = p; seat[i].since = now; continue; }
            if (now - seat[i].since > limit) { raw("BAD  hang in \""); raw(a); raw("\", no progress for the time limit\n"); stuck++; }
        }
        if (stuck) { if (stay) for (;;) sleep(1000); _exit(3); }
    }
    return NULL;
}
static void crashed(int n, siginfo_t *i, void *c) { void *a[60]; printf("BAD  crash signal %d at address %p\n", n, i->si_addr); fflush(stdout); backtrace_symbols_fd(a, backtrace(a, 60), 1); _exit(5); }
static __attribute__((unused)) void watch(void) {
    if (getenv("CRASH_TRACE")) { struct sigaction a = {.sa_sigaction = crashed, .sa_flags = SA_SIGINFO}; int all[] = {SIGILL, SIGSEGV, SIGBUS, SIGTRAP, SIGABRT}; for (int i = 0; i < 5; i++) sigaction(all[i], &a, NULL); }
    pthread_t t; int e = pthread_create(&t, NULL, watching, NULL); if (e) { printf("BAD  watchdog pthread_create %s\n", strerror(e)); _exit(4); } pthread_detach(t); if (getenv("START_AFTER")) sleep((unsigned)atoi(getenv("START_AFTER"))); }
// a cheap random number, one state per thread
static __attribute__((unused)) unsigned rnd(unsigned *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return *s; }
// wrong answers are counted and the first few are told, so that a flood stays readable
static atomic_int told;
#define WRONG(name, ...) do { if (atomic_fetch_add(&told, 1) < 12) bad(name, __VA_ARGS__); } while (0)
static __attribute__((unused)) int finish(const char *name) { CHECK(name, told == 0, "%d wrong answers (the first 12 are above)", told); END(); return told != 0; }

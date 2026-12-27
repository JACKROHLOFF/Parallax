// clock.c: a clock that jumps. Linked into parallel/bare's loader in the place of the C library's waiting and time functions (--wrap, see build.sh); BARE_JUMP=1 switches it on, else everything goes through as before.
// The app's time is real time plus an offset. As long as one thread works, time passes as it always does. When every thread of the process only waits, nothing can happen before the earliest deadline: the offset grows by what is missing, and that one thread
// wakes. A program that animates for a quarter of a second, or a tester that waits until a window has settled, costs what it computes and no more. Nobody inside can tell, unless they ask somebody outside.
// Whatever isn't known to be idle counts as working (a thread that wants a lock, that reads from a file, that joins another): then the deadlines pass in real time, as without this file. So a mistake here costs speed and never blocks anybody.
#define _GNU_SOURCE
#include <errno.h>
#include <linux/futex.h>
#include <poll.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
#include <stdio.h>

typedef uint64_t u64;
#define NEVER (~0ull)
int __real_clock_gettime(clockid_t, struct timespec *); int __real_pthread_cond_wait(pthread_cond_t *, pthread_mutex_t *); int __real_pthread_cond_timedwait(pthread_cond_t *, pthread_mutex_t *, const struct timespec *);
int __real_pthread_cond_signal(pthread_cond_t *); int __real_pthread_cond_broadcast(pthread_cond_t *); int __real_nanosleep(const struct timespec *, struct timespec *); int __real_usleep(useconds_t); unsigned __real_sleep(unsigned);
int __real_pthread_create(pthread_t *, const pthread_attr_t *, void *(*)(void *), void *); int __real_poll(struct pollfd *, nfds_t, int); time_t __real_time(time_t *); int __real_gettimeofday(struct timeval *, void *);

static int on = -1; static _Atomic int64_t ahead; static _Atomic long jumps, slept;
struct waiter { struct waiter *next; const void *cond; u64 due; _Atomic int state; /* 0 waits, 1 called, 2 its time has come */ };
static struct waiter *first; static pthread_mutex_t gate = PTHREAD_MUTEX_INITIALIZER; static int working = 1, outside;  // outside: threads that wait for something that may come from another process

static int jumping(void) { if (on < 0) { const char *e = getenv("BARE_JUMP"); on = e && *e && *e != '0'; } return on; }
static u64 mono(void) { struct timespec t; __real_clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ull + t.tv_nsec + ahead; }
static u64 wall(void) { struct timespec t; __real_clock_gettime(CLOCK_REALTIME, &t); return t.tv_sec * 1000000000ull + t.tv_nsec + ahead; }
static void sleepOn(_Atomic int *at, u64 ns) { struct timespec t = {ns / 1000000000, ns % 1000000000}; syscall(SYS_futex, at, FUTEX_WAIT_PRIVATE, 0, ns == NEVER ? 0 : &t, 0, 0); }
static void wake(struct waiter *w, int state) { w->state = state; syscall(SYS_futex, &w->state, FUTEX_WAKE_PRIVATE, 1, 0, 0, 0); }  // the waiter lies on a stack that may be gone by now; a wake-up for nobody does no harm
static void drop(struct waiter *w) { for (struct waiter **p = &first; *p; p = &(*p)->next) if (*p == w) { *p = w->next; return; } }

static void idle(void) {  // with the gate held, after somebody stopped working
    if (working > 0) return;
    if (outside > 0) { pthread_mutex_unlock(&gate); struct timespec t = {0, 1000000}; __real_nanosleep(&t, 0); pthread_mutex_lock(&gate); if (working > 0) return; }
    struct waiter *next = 0; for (struct waiter *w = first; w; w = w->next) if (w->due != NEVER && (!next || w->due < next->due)) next = w;
    if (!next) return;
    u64 now = mono(); if (next->due > now) { ahead += next->due - now; slept += next->due - now; jumps++; }
    drop(next); working++; wake(next, 2);
}

static int waitFor(const void *cond, pthread_mutex_t *m, u64 due) {
    struct waiter w = {0, cond, due, 0}; pthread_mutex_lock(&gate); struct waiter **p = &first; while (*p) p = &(*p)->next; *p = &w;
    if (m) pthread_mutex_unlock(m);
    working--; idle(); pthread_mutex_unlock(&gate);
    while (!w.state) {
        if (due == NEVER) { sleepOn(&w.state, NEVER); continue; }
        u64 now = mono(); if (now < due) { sleepOn(&w.state, due - now); if (w.state) break; now = mono(); if (now < due) continue; }
        pthread_mutex_lock(&gate); if (!w.state) { drop(&w); working++; w.state = 2; } pthread_mutex_unlock(&gate);
    }
    pthread_mutex_lock(&gate); pthread_mutex_unlock(&gate);  // whoever woke us is done with w
    int state = w.state; if (m) pthread_mutex_lock(m); return state == 2 ? ETIMEDOUT : 0;
}

int __wrap_clock_gettime(clockid_t c, struct timespec *t) { int r = __real_clock_gettime(c, t); if (!r && jumping() && (c == CLOCK_REALTIME || c == CLOCK_MONOTONIC)) { u64 n = t->tv_nsec + ahead; t->tv_sec += n / 1000000000; t->tv_nsec = n % 1000000000; } return r; }
time_t __wrap_time(time_t *t) { if (!jumping()) return __real_time(t); time_t n = wall() / 1000000000; if (t) *t = n; return n; }
int __wrap_gettimeofday(struct timeval *t, void *z) { if (!jumping()) return __real_gettimeofday(t, z); u64 n = wall(); if (t) { t->tv_sec = n / 1000000000; t->tv_usec = n % 1000000000 / 1000; } return 0; }
int __wrap_pthread_cond_wait(pthread_cond_t *c, pthread_mutex_t *m) { return jumping() ? waitFor(c, m, NEVER) : __real_pthread_cond_wait(c, m); }
int __wrap_pthread_cond_timedwait(pthread_cond_t *c, pthread_mutex_t *m, const struct timespec *t) {
    if (!jumping()) return __real_pthread_cond_timedwait(c, m, t);
    u64 at = t->tv_sec * 1000000000ull + t->tv_nsec, now = wall(); if (t->tv_sec > 1ll << 33) return waitFor(c, m, NEVER); return waitFor(c, m, mono() + (at > now ? at - now : 0));
}
static int call(const void *c, int all) {
    pthread_mutex_lock(&gate); for (struct waiter **p = &first; *p;) { struct waiter *w = *p; if (w->cond != c) { p = &w->next; continue; } *p = w->next; working++; wake(w, 1); if (!all) break; } pthread_mutex_unlock(&gate); return 0;
}
int __wrap_pthread_cond_signal(pthread_cond_t *c) { return jumping() ? call(c, 0) : __real_pthread_cond_signal(c); }
int __wrap_pthread_cond_broadcast(pthread_cond_t *c) { return jumping() ? call(c, 1) : __real_pthread_cond_broadcast(c); }
int __wrap_nanosleep(const struct timespec *t, struct timespec *rest) { if (!jumping()) return __real_nanosleep(t, rest); waitFor(0, 0, mono() + t->tv_sec * 1000000000ull + t->tv_nsec); if (rest) rest->tv_sec = rest->tv_nsec = 0; return 0; }
int __wrap_usleep(useconds_t u) { if (!jumping()) return __real_usleep(u); waitFor(0, 0, mono() + u * 1000ull); return 0; }
unsigned __wrap_sleep(unsigned s) { if (!jumping()) return __real_sleep(s); waitFor(0, 0, mono() + s * 1000000000ull); return 0; }
int __wrap_poll(struct pollfd *f, nfds_t n, int ms) {
    if (!jumping() || !ms) return __real_poll(f, n, ms);
    int r = __real_poll(f, n, 0); if (r) return r;
    if (ms > 0) { waitFor(0, 0, mono() + ms * 1000000ull); return __real_poll(f, n, 0); }
    pthread_mutex_lock(&gate); outside++; working--; idle(); pthread_mutex_unlock(&gate); r = __real_poll(f, n, ms); int e = errno; pthread_mutex_lock(&gate); outside--; working++; pthread_mutex_unlock(&gate); errno = e; return r;
}

struct begin { void *(*what)(void *); void *with; };
static void over(void *nothing) { pthread_mutex_lock(&gate); working--; idle(); pthread_mutex_unlock(&gate); }
static void *thread(void *p) { struct begin b = *(struct begin *)p; free(p); void *r; pthread_cleanup_push(over, 0); r = b.what(b.with); pthread_cleanup_pop(1); return r; }
int __wrap_pthread_create(pthread_t *t, const pthread_attr_t *a, void *(*what)(void *), void *with) {
    if (!jumping()) return __real_pthread_create(t, a, what, with);
    struct begin *b = malloc(sizeof *b); b->what = what; b->with = with; pthread_mutex_lock(&gate); working++; pthread_mutex_unlock(&gate); int r = __real_pthread_create(t, a, thread, b); if (r) { free(b); pthread_mutex_lock(&gate); working--; pthread_mutex_unlock(&gate); } return r;
}
// A fault is told by the loader, which knows the guest's names and this machine's registers; a rider that listens for the same signals (witness.m) expects a Mac's. BARE_OWN_FAULTS=1: the first one who asks keeps them.
#include <signal.h>
int __real_sigaction(int, const struct sigaction *, struct sigaction *);
int __wrap_sigaction(int n, const struct sigaction *a, struct sigaction *was) {
    static _Atomic int taken[65]; static int own = -1; if (own < 0) own = getenv("BARE_OWN_FAULTS") != 0;
    if (own && a && (n == SIGSEGV || n == SIGBUS || n == SIGILL || n == SIGABRT || n == SIGFPE || n == SIGTRAP) && atomic_exchange(&taken[n], 1)) return __real_sigaction(n, 0, was);
    return __real_sigaction(n, a, was);
}
// BARE_PROFILE=1: where the time goes, by the names of Darling's functions: itself, and with all that it calls
#include <string.h>
#include <ucontext.h>
const char *bare_where(void *, unsigned long *, const char **);
enum { SAMPLES = 60000, DEEP = 48 }; static void *(*stacks)[DEEP]; static _Atomic int samples;
static void sampled(int n, siginfo_t *i, void *c) {
    int k = samples++; if (k >= SAMPLES) return; greg_t *r = ((ucontext_t *)c)->uc_mcontext.gregs; stacks[k][0] = (void *)r[REG_RIP]; uintptr_t *f = (void *)r[REG_RBP]; uintptr_t low = r[REG_RSP];
    for (int d = 1; d < DEEP; d++) { if ((uintptr_t)f < low || (uintptr_t)f > low + (8 << 20) || ((uintptr_t)f & 7)) break; stacks[k][d] = (void *)f[1]; if (f[0] <= (uintptr_t)f) break; f = (void *)f[0]; }
}
__attribute__((constructor)) static void profile(void) {
    if (!getenv("BARE_PROFILE")) return;
    stacks = calloc(SAMPLES, sizeof *stacks); struct sigaction a = {.sa_sigaction = sampled, .sa_flags = SA_SIGINFO | SA_RESTART}; __real_sigaction(SIGPROF, &a, 0); struct itimerval t = {{0, 2000}, {0, 2000}}; setitimer(ITIMER_PROF, &t, 0);
}
struct spot { const char *name; int self, all, last; };
static int bySelf(const void *a, const void *b) { return ((struct spot *)b)->self - ((struct spot *)a)->self; } static int byAll(const void *a, const void *b) { return ((struct spot *)b)->all - ((struct spot *)a)->all; }
static void profiled(void) {
    struct itimerval z = {0}; setitimer(ITIMER_PROF, &z, 0); int n = samples < SAMPLES ? samples : SAMPLES, m = 0; struct spot *t = calloc(40000, sizeof *t);
    for (int k = 0; k < n; k++) for (int d = 0; d < DEEP && stacks[k][d]; d++) { unsigned long o; const char *w = bare_where(stacks[k][d], &o, 0) ?: "(this computer's)"; unsigned h = 0; for (const char *c = w; *c; c++) h = h * 31 + *c; int i = h % 40000; while (t[i].name && strcmp(t[i].name, w)) i = (i + 1) % 40000; if (!t[i].name) { if (++m > 39000) return; t[i].name = w; t[i].last = -1; } if (!d) t[i].self++; if (t[i].last != k) t[i].all++, t[i].last = k; }
    fprintf(stderr, "PROFILE %d samples of 2 ms\n", n); qsort(t, 40000, sizeof *t, bySelf); for (int i = 0; i < 25 && t[i].self; i++) fprintf(stderr, "PROFILE self %5.1f %%  %s\n", 100. * t[i].self / n, t[i].name); qsort(t, 40000, sizeof *t, byAll); for (int i = 0; i < 70 && t[i].all; i++) fprintf(stderr, "PROFILE with %5.1f %%  %s\n", 100. * t[i].all / n, t[i].name);
}
static void told(void) { if (stacks) profiled(); if (on > 0 && getenv("BARE_JUMP_SAY")) fprintf(stderr, "clock: %ld jumps over %.1f s\n", (long)jumps, slept / 1e9); }
// The guest's own calls of these names, which the loader would otherwise take straight from the C library
struct shim { const char *name; void *at; };
#define GIVE(n) static const struct shim give_##n __attribute__((section("shims"), used)) = {"_" #n, (void *)__wrap_##n}
GIVE(gettimeofday); GIVE(time); GIVE(nanosleep); GIVE(usleep); GIVE(sleep); GIVE(poll);
static const struct shim give_told __attribute__((section("shims"), used)) = {"_bare_told", (void *)told};  // the conductor calls it before the end

// What parallel/bare's stand-in for libSystem lacks and apps were seen to ask for: the log of programs built with macOS 10.12's headers
static void noLog(void) { } static long aLog[8]; static void *makeLog(void) { return aLog; } static const struct shim give_make __attribute__((section("shims"), used)) = {"__os_log_create", (void *)makeLog};
static const struct shim give_log __attribute__((section("shims"), used)) = {"__os_log_internal", (void *)noLog};

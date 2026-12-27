// Threads made and ended in many ways: every return value comes back, every detached thread runs, every TLS destructor and
// cleanup handler runs once, a cancelled thread is told as cancelled, and stacks are reused clean of each other.
#include "watch.h"
#include <semaphore.h>
#define THREADS 6
static double until; static pthread_key_t key; static atomic_ulong made, joined, detached, detached_ran, set, destroyed, cancelled, cleaned, exits;
static __thread uint64_t mine[8];
static void destroy(void *p) { uint64_t *q = p; if (q[0] != 0x5AFE5AFE5AFE5AFEull || q[1] != (uint64_t)(uintptr_t)p) WRONG("tls-destructor", "a wrong value"); q[0] = 0; free(q); atomic_fetch_add(&destroyed, 1); }
static void put(void) { uint64_t *q = malloc(16); q[0] = 0x5AFE5AFE5AFE5AFEull; q[1] = (uint64_t)(uintptr_t)q; if (pthread_getspecific(key)) WRONG("tls-of-a-new-thread", "not empty"); for (int i = 0; i < 8; i++) if (mine[i]) WRONG("__thread-of-a-new-thread", "not zero"); for (int i = 0; i < 8; i++) mine[i] = ~0ull; pthread_setspecific(key, q); atomic_fetch_add(&set, 1); }
__attribute__((noinline)) static void deep(int n, void *v) { volatile char pad[512]; memset((void *)pad, n, sizeof pad); if (n) deep(n - 1, v); else { atomic_fetch_add(&exits, 1); pthread_exit(v); } pad[0]++; }
static void *returns(void *v) { put(); return (void *)((uintptr_t)v ^ 0xffff); }
static void *exits_(void *v) { put(); deep(40, (void *)((uintptr_t)v ^ 0xffff)); return NULL; }
static void *loose(void *v) { put(); atomic_fetch_add(&detached_ran, 1); return NULL; }
struct waiter { pthread_mutex_t m; pthread_cond_t c; int pipe[2]; atomic_int in, clean, held; int way; };
static void clean(void *p) { struct waiter *w = p; if (w->way == 0) { if (pthread_mutex_trylock(&w->m) == EBUSY) w->held = 1; pthread_mutex_unlock(&w->m); } w->clean++; atomic_fetch_add(&cleaned, 1); }
static void *waits(void *p) {
    struct waiter *w = p; char b; put();
    if (w->way == 0) pthread_mutex_lock(&w->m);
    pthread_cleanup_push(clean, w); w->in = 1;
    if (w->way == 0) for (;;) pthread_cond_wait(&w->c, &w->m);       // POSIX: a cancelled wait has the mutex again in the handler
    else if (w->way == 1) read(w->pipe[0], &b, 1);
    else if (w->way == 2) sleep(1000);
    else for (;;) pthread_testcancel();
    pthread_cleanup_pop(1); return (void *)7;
}
static void *maker(void *id) {
    int s = sit("start"); unsigned r = 31 + 7 * (unsigned)(uintptr_t)id;
    while (seconds() < until) {
        pthread_t t[8]; int n = (int)(rnd(&r) % 8) + 1, e;
        at(s, "create"); for (long i = 0; i < n; i++) { e = pthread_create(&t[i], NULL, rnd(&r) & 1 ? returns : exits_, (void *)(i * 16 + 1)); if (e) { WRONG("create", "%s", strerror(e)); n = (int)i; break; } atomic_fetch_add(&made, 1); }
        at(s, "join"); for (long i = 0; i < n; i++) { void *v = NULL; e = pthread_join(t[i], &v); if (e || (uintptr_t)v != (uintptr_t)((i * 16 + 1) ^ 0xffff)) WRONG("join", "%d, value %p", e, v); atomic_fetch_add(&joined, 1); }
        at(s, "detached"); pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setdetachstate(&a, PTHREAD_CREATE_DETACHED); pthread_attr_setstacksize(&a, 65536 * (rnd(&r) % 4 + 1));
        if (!(e = pthread_create(&t[0], &a, loose, NULL))) atomic_fetch_add(&detached, 1); else WRONG("create-detached", "%s", strerror(e)); pthread_attr_destroy(&a);
        struct waiter w = {.m = PTHREAD_MUTEX_INITIALIZER, .c = PTHREAD_COND_INITIALIZER, .way = (int)(rnd(&r) % 4)}; pipe(w.pipe);
        static const char *const names[] = {"cancel a cond_wait", "cancel a read", "cancel a sleep", "cancel at testcancel"}; at(s, names[w.way]);
        if (!(e = pthread_create(&t[0], NULL, waits, &w))) {
            while (!w.in) sched_yield(); if (rnd(&r) & 1) usleep(rnd(&r) % 300); pthread_cancel(t[0]); void *v; e = pthread_join(t[0], &v);
            if (e || v != PTHREAD_CANCELED || w.clean != 1 || (w.way == 0 && !w.held)) WRONG(names[w.way], "join %d value %p, cleaned %d times, mutex held %d", e, v, w.clean, w.held);
            atomic_fetch_add(&cancelled, 1);
        } else WRONG("create", "%s", strerror(e));
        close(w.pipe[0]); close(w.pipe[1]);
    }
    rise(s); return NULL;
}
int main(void) {
    watch(); pthread_key_create(&key, destroy); until = seconds() + budget(20); double b = seconds(); pthread_t t[THREADS];
    for (long i = 0; i < THREADS; i++) pthread_create(&t[i], NULL, maker, (void *)i); for (int i = 0; i < THREADS; i++) pthread_join(t[i], NULL);
    int s = sit("last detached threads"); for (double w = seconds() + 15; (detached_ran != detached || destroyed != set) && seconds() < w;) usleep(10000); rise(s);
    note("threads", "%lu joined, %lu detached, %lu cancelled, %lu left by pthread_exit from depth 40, %.0f us each on 6 makers", joined, detached, cancelled, exits, (seconds() - b) * 1e6 / (made + detached + cancelled));
    CHECK("every-detached-thread-ran", detached == detached_ran, "%lu of %lu", detached_ran, detached); CHECK("every-tls-destructor-once", set == destroyed, "%lu set, %lu destroyed", set, destroyed); CHECK("every-cleanup-once", cancelled == cleaned, "%lu cancelled, %lu cleaned", cancelled, cleaned);
    return finish("threads-exact");
}

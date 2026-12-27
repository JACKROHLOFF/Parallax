// POSIX: after pthread_join() the memory given with pthread_attr_setstack() is the program's again. libpthread waits for a
// semaphore that the kernel signals when the thread is off its stack (pthread_cancelable.c: "the joiner may quickly deallocate
// the stack with rather dire consequences"). Here the joiner takes the memory away at once.
#include "watch.h"
#include <sys/mman.h>
#define SIZE (256 * 1024)
static atomic_ulong done; static double until;
static void *body(void *a) { volatile char x[2000]; memset((void *)x, 1, sizeof x); if ((uintptr_t)a & 1) usleep(((uintptr_t)a >> 1) % 300); return a; }
static void *maker(void *id) {
    int s = sit("own stacks"); unsigned r = 77 + (unsigned)(uintptr_t)id;
    while (seconds() < until) {
        char *m = mmap(NULL, SIZE, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0); if (m == MAP_FAILED) { WRONG("mmap", "%s", strerror(errno)); break; }
        pthread_attr_t a; pthread_attr_init(&a); int e = pthread_attr_setstack(&a, m, SIZE); if (e) { WRONG("setstack", "%s", strerror(e)); break; }
        pthread_t t; void *arg = (void *)(uintptr_t)(rnd(&r) | 1), *got = NULL;
        if ((e = pthread_create(&t, &a, body, arg))) { WRONG("create", "%s", strerror(e)); break; }
        if (rnd(&r) % 4 == 0) usleep(rnd(&r) % 500);
        e = pthread_join(t, &got); if (e || got != arg) WRONG("join", "%d %p for %p", e, got, arg);
        if (rnd(&r) & 1) memset(m, 0xa5, SIZE);   // whoever still stands on it returns to 0xa5a5a5a5a5a5a5a5
        munmap(m, SIZE); pthread_attr_destroy(&a); atomic_fetch_add(&done, 1); atomic_fetch_add(&seat[s].pulse, 1);
    }
    rise(s); return NULL;
}
int main(void) {
    watch(); until = seconds() + budget(15); pthread_t t[4]; for (long i = 0; i < 4; i++) pthread_create(&t[i], NULL, maker, (void *)i); for (int i = 0; i < 4; i++) pthread_join(t[i], NULL);
    note("threads-on-own-stacks", "%lu", done); return finish("stack-is-free-after-join");
}

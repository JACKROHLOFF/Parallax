// A lock for readers and writers, 16 threads, while the process gets a signal every 100 us: a wait that a signal interrupts begins again and gets the lock in
// its turn (POSIX: these functions never answer EINTR, and "the thread shall resume waiting"). After libpthread/tests/rwlock-signal.c, which has no limit of time.
#include "watch.h"
static pthread_rwlock_t lock = PTHREAD_RWLOCK_INITIALIZER; static atomic_int over, writers, readers; static atomic_ulong turns; static double until;
static void on(int s) {}
static void *sender(void *_) { while (!over) { usleep(100); kill(getpid(), SIGWINCH); } return NULL; }
static void *worker(void *_) {
    int s = sit("rwlock"); sigset_t m; sigemptyset(&m); sigaddset(&m, SIGWINCH); pthread_sigmask(SIG_UNBLOCK, &m, NULL);
    for (unsigned i = 0; seconds() < until; i++) {
        bool write = i & 2, try = i & 1; at(s, write ? "wrlock" : "rdlock");
        int e = write ? (try ? pthread_rwlock_trywrlock : pthread_rwlock_wrlock)(&lock) : (try ? pthread_rwlock_tryrdlock : pthread_rwlock_rdlock)(&lock);
        if (e == EBUSY && try) continue;
        if (e) { WRONG("lock", "%s", strerror(e)); continue; }
        if (write) { if (atomic_fetch_add(&writers, 1) || readers) WRONG("writer-alone", "%d writers, %d readers", writers, readers); atomic_fetch_sub(&writers, 1); }
        else { atomic_fetch_add(&readers, 1); if (writers) WRONG("reader-without-writer", "%d", writers); atomic_fetch_sub(&readers, 1); }
        if ((e = pthread_rwlock_unlock(&lock))) WRONG("unlock", "%s", strerror(e));
        turns++;
    }
    rise(s); return NULL;
}
int main(void) {
    signal(SIGWINCH, on); sigset_t m; sigfillset(&m); sigdelset(&m, SIGINT); pthread_sigmask(SIG_BLOCK, &m, NULL); watch(); until = seconds() + budget(10);
    pthread_t t[16], k; for (int i = 0; i < 16; i++) pthread_create(&t[i], NULL, worker, NULL); pthread_create(&k, NULL, sender, NULL);
    for (int i = 0; i < 16; i++) pthread_join(t[i], NULL); over = 1; pthread_join(k, NULL); note("turns", "%lu", turns); return finish("rwlock-under-signals");
}

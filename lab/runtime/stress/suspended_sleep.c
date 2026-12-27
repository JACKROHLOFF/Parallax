// thread_suspend() and thread_resume() are no signals: they neither end a sleep of the thread nor start it again. Debuggers, crash
// reporters, garbage collectors and profilers do this to every thread of a program. 30 ms of waiting, asked for in the ways that take a time.
#include "watch.h"
#include <mach/mach.h>
#include <poll.h>
#include <signal.h>
#include <sys/event.h>
#include <sys/select.h>
#include <sys/socket.h>
static atomic_int up, over; static atomic_uint way; static struct { const char *name; unsigned long n, early, late; double worst; int e; } w[] = {{"nanosleep"}, {"poll"}, {"select"}, {"kevent"}, {"cond_timedwait"}, {"mach_msg-timeout"}, {"recv-SO_RCVTIMEO"}, {"semaphore_timedwait"}, {"sigtimedwait-by-alarm"}};
#define WAYS 8
static int wait30(int k, int kq, mach_port_t port, int sock, semaphore_t sem) {
    struct timespec t = {0, 30000000}; static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t c = PTHREAD_COND_INITIALIZER; int r;
    switch (k) {
    case 0: return nanosleep(&t, NULL);
    case 1: return poll(NULL, 0, 30);
    case 2: { struct timeval v = {0, 30000}; return select(0, NULL, NULL, NULL, &v); }
    case 3: { struct kevent e; return kevent(kq, NULL, 0, &e, 1, &t); }
    case 4: pthread_mutex_lock(&m); r = pthread_cond_timedwait_relative_np(&c, &m, &t); pthread_mutex_unlock(&m); return r == ETIMEDOUT || !r ? 0 : (errno = r, -1);
    case 5: { char b[256]; kern_return_t x = mach_msg((mach_msg_header_t *)b, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof b, port, 30, MACH_PORT_NULL); return x == MACH_RCV_TIMED_OUT ? 0 : (errno = (int)(x & 0xffff), -1); }
    case 6: { char b; r = (int)recv(sock, &b, 1, 0); return r < 0 && errno == EAGAIN ? 0 : (r >= 0 ? (errno = 0, -1) : -1); }
    default: { mach_timespec_t v = {0, 30000000}; kern_return_t x = semaphore_timedwait(sem, v); return x == KERN_OPERATION_TIMED_OUT ? 0 : (errno = x, -1); }
    }
}
static void *sleeper(void *_) {
    int s = sit("start"), kq = kqueue(), p[2]; mach_port_t port; semaphore_t sem; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &port); semaphore_create(mach_task_self(), &sem, SYNC_POLICY_FIFO, 0); socketpair(AF_UNIX, SOCK_STREAM, 0, p); struct timeval v = {0, 30000}; setsockopt(p[0], SOL_SOCKET, SO_RCVTIMEO, &v, sizeof v);
    up = 1; while (!over) { int k = (int)way; at(s, w[k].name); double b = seconds(); int r = wait30(k, kq, port, p[0], sem), e = errno; double d = seconds() - b; w[k].n++; if (r) { w[k].early++; w[k].e = e; } else if (d < 0.0285 && k != 4 /* POSIX lets a wait for a condition end by itself */) w[k].early++; if (d > 0.5) w[k].late++; if (d > w[k].worst) w[k].worst = d; }
    rise(s); return NULL;
}
int main(void) {
    watch(); pthread_t z; pthread_create(&z, NULL, sleeper, NULL); while (!up) usleep(100); thread_t t = pthread_mach_thread_np(z); int s = sit("suspend and resume"); unsigned r = 8; unsigned long halts = 0; double each = budget(16) / WAYS; if (each > 15) each = 15;
    for (int k = 0; k < WAYS; k++) { way = k; for (double until = seconds() + each; seconds() < until;) { usleep(1000 + rnd(&r) % 6000); kern_return_t e = thread_suspend(t); if (e) WRONG("thread_suspend", "0x%x", e); e = thread_resume(t); if (e) WRONG("thread_resume", "0x%x", e); halts++; atomic_fetch_add(&seat[s].pulse, 1); } usleep(100000); }
    over = 1; at(s, "join"); pthread_join(z, NULL); note("suspensions", "%lu", halts);
    for (int k = 0; k < WAYS; k++) { note(w[k].name, "%lu waits of 30 ms, the longest %.0f ms", w[k].n, w[k].worst * 1e3); if (w[k].early) WRONG(w[k].name, "%lu of %lu ended early (last error %d %s)", w[k].early, w[k].n, w[k].e, strerror(w[k].e)); if (w[k].late) WRONG(w[k].name, "%lu of %lu took more than 0.5 s, the longest %.1f s: started again after each suspension", w[k].late, w[k].n, w[k].worst); }
    return finish("a-sleep-stays-as-long-as-it-was-asked");
}

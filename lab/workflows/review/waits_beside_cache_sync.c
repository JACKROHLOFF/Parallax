// waits_beside_cache_sync.c: with restartable ranges switched on, the Objective-C runtime sends every thread a Linux signal each time it frees method caches. No program may notice: a wait neither ends early with EINTR nor begins anew.
//   clang -o t waits_beside_cache_sync.c && ./t        needs a whole Darling; on macOS it must pass too
#include "check.h"
#include <errno.h>
#include <mach/mach.h>
#include <poll.h>
#include <pthread.h>
#include <string.h>
#include <sys/event.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
typedef struct { uint64_t location; unsigned short length, recovery_offs; unsigned int flags; } range_t;
extern kern_return_t task_restartable_ranges_register(task_t, range_t *, mach_msg_type_number_t), task_restartable_ranges_synchronize(task_t);
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static volatile int stop; static const char *names[] = {"select", "pselect", "poll", "kevent", "nanosleep", "pthread_cond_timedwait", "recv with a time limit"};
typedef struct { int kind, wrong; double took; char why[60]; } job;
static void *waits(void *a) {
  job *j = a; int p[2]; pipe(p); int s[2]; socketpair(AF_UNIX, SOCK_STREAM, 0, s); struct timeval tv = {1, 0}; setsockopt(s[0], SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv); int q = kqueue(); struct kevent e; EV_SET(&e, p[0], EVFILT_READ, EV_ADD, 0, 0, 0); kevent(q, &e, 1, NULL, 0, NULL);
  struct timespec one = {1, 0}, until; pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; pthread_cond_t c = PTHREAD_COND_INITIALIZER; fd_set r; FD_ZERO(&r); FD_SET(p[0], &r); struct pollfd f = {p[0], POLLIN, 0}; char b; int got = 0, want = 0; double t = now(); errno = 0;
  switch (j->kind) {
    case 0: got = select(p[0] + 1, &r, NULL, NULL, &tv); break; case 1: got = pselect(p[0] + 1, &r, NULL, NULL, &one, NULL); break; case 2: got = poll(&f, 1, 1000); break; case 3: got = kevent(q, NULL, 0, &e, 1, &one); break; case 4: got = nanosleep(&one, NULL); break;
    case 5: clock_gettime(CLOCK_REALTIME, &until); until.tv_sec++; pthread_mutex_lock(&m); got = pthread_cond_timedwait(&c, &m, &until); want = ETIMEDOUT; break; case 6: got = (int)recv(s[0], &b, 1, 0); want = -1; if (errno == EAGAIN) errno = 0; break;
  }
  int e2 = errno; j->took = now() - t; if (got != want || (want == -1 && e2)) { j->wrong = 1; snprintf(j->why, sizeof j->why, "%d, %s", got, strerror(e2)); } return NULL;
}
int main(void) {
  range_t mine = {(uint64_t)(uintptr_t)&waits, 1, 0, 0}; kern_return_t k = task_restartable_ranges_register(mach_task_self(), &mine, 1); printf("note registered: %d (the runtime may have done it already)\n", k);
  job j[7]; pthread_t t[7]; for (int i = 0; i < 7; i++) { j[i] = (job){.kind = i}; pthread_create(&t[i], NULL, waits, &j[i]); } int n = 0; double end = now() + 1.4;
  while (now() < end) { if (task_restartable_ranges_synchronize(mach_task_self())) { expect(0, "the call succeeds", "failed after %d", n); break; } n++; usleep(20000); } printf("note %d rounds\n", n);
  for (int i = 0; i < 7; i++) { pthread_join(t[i], NULL); char a[80]; snprintf(a, sizeof a, "%s isn't disturbed", names[i]); expect(!j[i].wrong, a, "%s", j[i].why); snprintf(a, sizeof a, "%s takes its second", names[i]); expect(j[i].took > 0.98 && j[i].took < 1.35, a, "%.2f s", j[i].took); }
  return finish();
}

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/event.h>
#include <sys/time.h>
#include <mach/mach.h>
#include <mach/semaphore.h>
int bad; void expect(int ok, const char *w) { if (!ok) { bad++; printf("FAIL %s\n", w); } }
semaphore_t s; void *later(void *q) { usleep(30000); semaphore_signal(s); usleep(30000); struct kevent k; EV_SET(&k, 9, EVFILT_USER, 0, NOTE_TRIGGER, 0, 0); kevent(*(int *)q, &k, 1, 0, 0, 0); return 0; }
int main(void) {
  int q = kqueue(), p[2]; expect(q >= 0 && !pipe(p), "kqueue"); struct kevent k[2], o[8]; EV_SET(&k[0], p[0], EVFILT_READ, EV_ADD, 0, 0, (void *)7); EV_SET(&k[1], 1, EVFILT_TIMER, EV_ADD | EV_ONESHOT, 0, 20, (void *)8); struct timespec none = {0, 0}, sec = {1, 0};
  expect(kevent(q, k, 2, o, 8, &none) == 0, "nothing yet"); if (write(p[1], "abc", 3)) {} int n = kevent(q, 0, 0, o, 8, &sec); expect(n == 1 && o[0].ident == p[0] && o[0].data == 3 && o[0].udata == (void *)7, "three bytes"); char b[8]; read(p[0], b, 8);
  n = kevent(q, 0, 0, o, 8, &sec); expect(n == 1 && o[0].filter == EVFILT_TIMER && o[0].udata == (void *)8, "the timer"); expect(kevent(q, 0, 0, o, 8, &(struct timespec){0, 50000000}) == 0, "once only");
  EV_SET(&k[0], 9, EVFILT_USER, EV_ADD | EV_CLEAR, 0, 0, (void *)3); kevent(q, k, 1, 0, 0, 0); semaphore_create(mach_task_self(), &s, 0, 0); pthread_t t; pthread_create(&t, 0, later, &q); expect(semaphore_timedwait(s, (mach_timespec_t){0, 1000000}) == KERN_OPERATION_TIMED_OUT, "times out"); expect(!semaphore_wait(s), "signalled");
  n = kevent(q, 0, 0, o, 8, &sec); expect(n == 1 && o[0].filter == EVFILT_USER && o[0].udata == (void *)3, "its own event"); EV_SET(&k[0], 77, EVFILT_READ, EV_DELETE, 0, 0, 0); n = kevent(q, k, 1, o, 1, &none); expect(n == 1 && o[0].flags & EV_ERROR && o[0].data == 2, "not there"); close(p[1]); EV_SET(&k[0], p[0], EVFILT_READ, EV_ADD, 0, 0, 0);
  n = kevent(q, 0, 0, o, 8, &sec); expect(n == 1 && o[0].flags & EV_EOF, "the end"); char big[70000]; memset(big, 1, sizeof big); expect(big[69999] == 1, "a large frame"); printf(bad ? "%d wrong\n" : "all right\n", bad); return bad; }

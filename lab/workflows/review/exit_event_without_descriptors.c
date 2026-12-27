// exit_event_without_descriptors.c: asking for the end of a child that is alive, while the program has no descriptor left, may fail, but not with ESRCH: libdispatch and NSTask take ESRCH as "it has ended" and report an end that never was.
//   clang -o t exit_event_without_descriptors.c && ./t        needs a whole Darling; on macOS it must pass too
#include "check.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <string.h>
#include <sys/event.h>
#include <sys/resource.h>
#include <sys/wait.h>
int main(void) {
  int q = kqueue(); pid_t child = fork(); if (!child) { pause(); _exit(0); }
  struct kevent e; EV_SET(&e, child, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, 0); struct rlimit l = {64, 64}; setrlimit(RLIMIT_NOFILE, &l); while (open("/dev/null", O_RDONLY) >= 0);
  errno = 0; int r = kevent(q, &e, 1, NULL, 0, NULL), why = errno; expect(kill(child, 0) == 0, "the child lives", "it doesn't"); expect(r == 0 || why != ESRCH, "nobody says that it has ended", "ESRCH"); printf("note kevent %d, %s\n", r, strerror(why));
  for (int i = 10; i < 64; i++) if (i != q) close(i); kill(child, SIGKILL); waitpid(child, NULL, 0); EV_SET(&e, child, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, 0); errno = 0; r = kevent(q, &e, 1, NULL, 0, NULL); expect(r == -1 && errno == ESRCH, "a child that is gone is ESRCH", "%d, %s", r, strerror(errno));
  return finish();
}

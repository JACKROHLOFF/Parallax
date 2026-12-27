// The end of a child is told by a dispatch source even if the child has ended before the source is made: libdispatch turns
// the kernel's ESRCH for a zombie into the event (event_kevent.c, rdar 5067725). NSTask's waitUntilExit lives on it.
// One child after another, the source made when the child is surely a zombie, then at random moments round its end.
// build: -fblocks
#include "watch.h"
#include <dispatch/dispatch.h>
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
int main(int n, char **v) {
    if (n > 1) return 0;
    watch(); int s = sit("start"), made = 0, lost[2] = {0, 0}, rounds[2] = {0, 0}; unsigned r = 12345;
    dispatch_queue_t q = dispatch_queue_create("ends", NULL);
    double until = seconds() + budget(15);
    while (seconds() < until || made < 6) {
        int zombie = made % 3 == 0; char *arg[] = {v[0], "child", NULL}; pid_t p;
        at(s, "posix_spawn");
        int e = posix_spawn(&p, v[0], NULL, NULL, arg, environ);
        if (e) { WRONG("spawn", "%s", strerror(e)); continue; }
        made++; rounds[zombie]++;
        at(s, "until the source is made");
        if (zombie) { siginfo_t i; while (waitid(P_PID, p, &i, WEXITED | WNOWAIT) < 0 && errno == EINTR); usleep(20000); } else usleep(rnd(&r) % 12000);
        at(s, "for the source");
        dispatch_semaphore_t ended = dispatch_semaphore_create(0);
        dispatch_source_t d = dispatch_source_create(DISPATCH_SOURCE_TYPE_PROC, p, DISPATCH_PROC_EXIT, q);
        dispatch_source_set_event_handler(d, ^{ dispatch_semaphore_signal(ended); });
        dispatch_resume(d);
        if (dispatch_semaphore_wait(ended, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC))) { lost[zombie]++; WRONG(zombie ? "end-of-a-zombie" : "end-round-the-moment", "round %d: no event within 5 s", made); }
        dispatch_source_cancel(d); int st; while (waitpid(p, &st, 0) < 0 && errno == EINTR);
        if (made == 40 && told > 10) break;
    }
    note("sources-on-zombies", "%d, lost %d", rounds[1], lost[1]); note("sources-round-the-end", "%d, lost %d", rounds[0], lost[0]);
    return finish("every-end-told");
}

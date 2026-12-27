// A signal to the whole process group while one of its programs forks: the new child gets it like any other process, its handler runs or
// not, and the child goes on. The parent's fork() returns. (In Darling the child can't handle signals before it has checked in with the server.)
#include "watch.h"
#include <signal.h>
#include <sys/wait.h>
static atomic_int over; static atomic_ulong sent, handled;
static void on(int s) { atomic_fetch_add(&handled, 1); }
static void *sender(void *_) { unsigned r = 9; while (!over) { kill(0, SIGUSR1); sent++; usleep(rnd(&r) % 300 + 50); } return NULL; }
int main(void) {
    setpgid(0, 0); struct sigaction a = {.sa_handler = on, .sa_flags = SA_RESTART}; sigaction(SIGUSR1, &a, NULL); watch(); int s = sit("fork"), n = 0, wrong = 0; pthread_t t; pthread_create(&t, NULL, sender, NULL);
    for (double until = seconds() + budget(15); seconds() < until;) { at(s, "fork"); pid_t p = fork(); if (p == 0) { alarm(30); for (volatile int i = 0; i < 20000; i++); _exit(7); } if (p < 0) { WRONG("fork", "%s", strerror(errno)); continue; } n++; int st = 0; pid_t w; at(s, "waitpid"); while ((w = waitpid(p, &st, 0)) < 0 && errno == EINTR); if (w != p || !WIFEXITED(st) || WEXITSTATUS(st) != 7) { wrong++; WRONG("child-under-group-signals", "fork %d: status 0x%x", n, st); } }
    over = 1; pthread_join(t, NULL); note("forks-under-group-signals", "%d, %d children wrong, %lu signals sent, %lu handled here", n, wrong, sent, handled); return finish("group-signals-and-fork");
}

// One thread takes events from a kqueue, another forks. Neither may wait for the other: the smallest form of the hang in spawn_storm
// (libkqueue formats a debug text, which takes the locale's lock, while it holds the lock of the kqueue; fork takes them the other way round).
#include "watch.h"
#include <sys/event.h>
#include <sys/wait.h>
static double until; static atomic_ulong events;
static void *taker(void *_) {
    int s = sit("kevent"), q = kqueue(), p[2]; pipe(p); struct kevent k; EV_SET(&k, p[1], EVFILT_WRITE, EV_ADD, 0, 0, NULL); if (kevent(q, &k, 1, NULL, 0, NULL)) WRONG("kevent-add", "%s", strerror(errno));
    while (seconds() < until) { struct kevent g; struct timespec t = {1, 0}; int n = kevent(q, NULL, 0, &g, 1, &t); if (n != 1 || g.ident != (uintptr_t)p[1]) WRONG("kevent", "%d events (an empty pipe can be written)", n); events++; atomic_fetch_add(&seat[s].pulse, 1); }
    rise(s); return NULL;
}
int main(void) {
    watch(); until = seconds() + budget(10); pthread_t t; pthread_create(&t, NULL, taker, NULL); int s = sit("fork"); unsigned long n = 0;
    while (seconds() < until) { pid_t p = fork(); if (p == 0) _exit(7); int st = 0; if (p < 0) WRONG("fork", "%s", strerror(errno)); else { while (waitpid(p, &st, 0) < 0 && errno == EINTR); if (!WIFEXITED(st) || WEXITSTATUS(st) != 7) WRONG("status", "0x%x", st); } n++; atomic_fetch_add(&seat[s].pulse, 1); }
    rise(s); pthread_join(t, NULL); note("forks", "%lu beside %lu events", n, events); return finish("kevent-beside-fork");
}

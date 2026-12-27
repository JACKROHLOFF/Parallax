// main_thread_leaves.c: the main thread ends with pthread_exit(), as dispatch_main() does in every service, and the others go on: threads, signals, memory, printf. Meant above all for a computer with 16 KB pages.
//   clang -o t main_thread_leaves.c && ./t        needs a whole Darling; on macOS it must pass too
#include "check.h"
#include <pthread.h>
#include <signal.h>
#include <string.h>
static volatile sig_atomic_t came; static pthread_t first; static void handler(int s) { came++; }
static void *little(void *a) { char *p = malloc(100000); memset(p, 1, 100000); free(p); return a; }
static void *rest(void *a) {
  usleep(300000); struct sigaction s = {0}; s.sa_handler = handler; sigaction(SIGUSR1, &s, NULL);
  for (int i = 0; i < 200; i++) { kill(getpid(), SIGUSR1); pthread_t t; if (pthread_create(&t, NULL, little, a)) break; void *r; pthread_join(t, &r); } usleep(100000);
  expect(came > 0, "signals reach those that remain", "none of 200"); pid_t c = fork(); if (!c) _exit(3); int st = 0; extern pid_t waitpid(pid_t, int *, int); waitpid(c, &st, 0); expect(st == 3 << 8, "a child can be started", "status %d", st);
  exit(finish());
}
int main(void) { first = pthread_self(); pthread_t t; pthread_create(&t, NULL, rest, NULL); pthread_exit(NULL); }

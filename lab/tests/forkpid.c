// forkpid: a child made by fork() knows its own number while its memory locks are reset (jemalloc in Firefox depends on it)
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
#include <pthread.h>
#include <os/lock.h>
#include <malloc/malloc.h>
#include <mach/mach.h>
static pid_t before, inchild_malloc; static os_unfair_lock lk = OS_UNFAIR_LOCK_INIT;
static void lock(malloc_zone_t *z) { before = getpid(); }
static void unlock(malloc_zone_t *z) { inchild_malloc = getpid(); }
static size_t size(malloc_zone_t *z, const void *p) { return 0; }
int main(void) {
  static malloc_introspection_t in; static malloc_zone_t z; in.force_lock = lock; in.force_unlock = unlock; in.reinit_lock = unlock; z.size = size; z.introspect = &in; z.version = 9; z.zone_name = "test"; malloc_zone_register(&z);
  pid_t me = getpid(); int fd[2]; pipe(fd);
  pid_t c = fork(); if (!c) { pid_t got[3] = { inchild_malloc, getpid(), getppid() }; write(fd[1], got, sizeof got); _exit(0); }
  pid_t got[3]; read(fd[0], got, sizeof got); int st; waitpid(c, &st, 0);
  printf("parent %d child %d: child sees itself as %d while its memory locks are reset, %d after, parent %d; %s\n", me, c, got[0], got[1], got[2], got[0] == c && got[1] == c ? "right" : "WRONG"); return 0; }

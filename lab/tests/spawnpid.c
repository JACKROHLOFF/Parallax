// spawnpid: the same for posix_spawn(); prints how often the child was given the number of its parent
#include <stdio.h>
#include <unistd.h>
#include <spawn.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <malloc/malloc.h>
extern char **environ; static pid_t *seen;
static void lock(malloc_zone_t *z) {}
static void unlock(malloc_zone_t *z) { pid_t p = getpid(); if (p != seen[0]) seen[1] = p; else seen[2]++; }
static size_t size(malloc_zone_t *z, const void *p) { return 0; }
int main(void) {
  static malloc_introspection_t in; static malloc_zone_t z; in.force_lock = lock; in.force_unlock = unlock; in.reinit_lock = unlock; z.size = size; z.introspect = &in; z.version = 9; z.zone_name = "test"; malloc_zone_register(&z);
  seen = mmap(0, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0); seen[0] = getpid();
  pid_t c; char *a[] = { "/usr/bin/true", 0 }; int e = posix_spawn(&c, a[0], 0, 0, a, environ), st = -1; waitpid(c, &st, 0);
  printf("spawn %d status %d; child %d calls itself %d; the parent's number was given %d times (1 is right)\n", e, st, c, seen[1], seen[2]); return !(seen[1] == c && seen[2] == 1); }

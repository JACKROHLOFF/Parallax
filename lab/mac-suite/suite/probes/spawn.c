// spawn.c: does a new process know its own number, also before it executes anything? 100 rounds of fork and posix_spawn.
// Like Firefox, this program has a memory zone of its own. The system calls the zone's handlers in the new process before
// exec, and they ask getpid(): "zone in spawn child" counts the rounds in which that answer was still the parent's.
#include <errno.h>
#include <malloc/malloc.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
extern char **environ;
static struct { volatile int calls; volatile pid_t unlock[4], reinit[4]; volatile int unlocks, reinits; } *seen; // shared with the children
static size_t z_size(malloc_zone_t *z, const void *p) { return 0; }
static void *z_malloc(malloc_zone_t *z, size_t n) { return NULL; }
static void *z_calloc(malloc_zone_t *z, size_t a, size_t b) { return NULL; }
static void z_free(malloc_zone_t *z, void *p) {}
static void *z_realloc(malloc_zone_t *z, void *p, size_t n) { return NULL; }
static void z_destroy(malloc_zone_t *z) {}
static void i_lock(malloc_zone_t *z) { seen->calls++; }
static void i_unlock(malloc_zone_t *z) { int n = seen->unlocks++; if (n < 4) seen->unlock[n] = getpid(); }
static void i_reinit(malloc_zone_t *z) { int n = seen->reinits++; if (n < 4) seen->reinit[n] = getpid(); }
static malloc_introspection_t intro = {.force_lock = i_lock, .force_unlock = i_unlock, .reinit_lock = i_reinit};
static malloc_zone_t zone = {.size = z_size, .malloc = z_malloc, .calloc = z_calloc, .valloc = z_malloc, .free = z_free, .realloc = z_realloc, .destroy = z_destroy, .zone_name = "maclab", .introspect = &intro, .version = 9};
// Did the zone's handlers, called in process c, ever see c's own number? 1 yes, 0 no, -1 no handler ran in a child at all.
static int zone_knew(pid_t c, pid_t me) {
  int child = seen->reinits + (seen->unlocks > 1 ? 1 : 0); if (!child) return -1;
  for (int i = 0; i < 4; i++) if (seen->reinit[i] == c || seen->unlock[i] == c) return 1; return 0; }
static void again(void) { seen->calls = seen->unlocks = seen->reinits = 0; for (int i = 0; i < 4; i++) seen->unlock[i] = seen->reinit[i] = 0; }
static int reap(pid_t p, int *status) {
  for (int i = 0; i < 500; i++) { pid_t r = waitpid(p, status, WNOHANG); if (r == p) return 0; if (r < 0) return -1; usleep(10000); }
  kill(p, SIGKILL); waitpid(p, status, 0); return 1; // hung for 5 s
}
int main(int argc, char **argv) {
  if (argc > 1) { printf("%d %d\n", getpid(), getppid()); return 0; } // the helper, after exec
  seen = mmap(NULL, sizeof *seen, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0); malloc_zone_register(&zone);
  int zone_fork = 0, zone_spawn = 0, zone_silent = 0;
  pid_t me = getpid(); // fills the parent's cached number
  int wrong_fork = 0, wrong_exec = 0, wrong_parent = 0, hung = 0, crashed = 0, failed = 0;
  for (int i = 0; i < 100; i++) {
    int fd[2], st; pid_t said[2] = {0, 0};
    if (pipe(fd)) return 2;
    again(); pid_t c = fork();
    if (c == 0) { pid_t a[2] = {getpid(), getppid()}; write(fd[1], a, sizeof a); _exit(0); } // before any exec
    close(fd[1]); read(fd[0], said, sizeof said); close(fd[0]);
    int r = reap(c, &st); hung += r == 1; crashed += r == 0 && WIFSIGNALED(st); wrong_fork += said[0] != c; wrong_parent += said[1] != me;
    int k = zone_knew(c, me); zone_fork += k == 0; zone_silent += k < 0;
    if (pipe(fd)) return 2;
    posix_spawn_file_actions_t fa; posix_spawn_file_actions_init(&fa); posix_spawn_file_actions_adddup2(&fa, fd[1], 1); posix_spawn_file_actions_addclose(&fa, fd[0]);
    char *av[] = {argv[0], "child", NULL}; char text[64] = ""; again(); int e = posix_spawn(&c, argv[0], &fa, NULL, av, environ);
    close(fd[1]); if (e) { failed++; close(fd[0]); continue; }
    read(fd[0], text, sizeof text - 1); close(fd[0]); r = reap(c, &st);
    hung += r == 1; crashed += r == 0 && WIFSIGNALED(st); wrong_exec += atoi(text) != c;
    k = zone_knew(c, me); zone_spawn += k == 0; zone_silent += k < 0;
  }
  int left = 0; while (waitpid(-1, NULL, WNOHANG) > 0) left++;
  printf("{\"rounds\":100,\"wrong own number after fork\":%d,\"wrong parent number after fork\":%d,\"wrong own number after spawn\":%d,\"zone in fork child wrong\":%d,\"zone in spawn child wrong\":%d,\"zone never called\":%d,\"hung\":%d,\"crashed\":%d,\"spawn failed\":%d,\"left over\":%d}\n",
         wrong_fork, wrong_parent, wrong_exec, zone_fork, zone_spawn, zone_silent, hung, crashed, failed, left);
  return zone_fork || zone_spawn || wrong_fork || wrong_parent || wrong_exec || hung || crashed || failed || left;
}

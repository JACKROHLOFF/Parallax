// Every call with a missing path must fail with EFAULT ("bad address"), as on macOS, and never stop the program.
#include <errno.h>
#include <fcntl.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>
static int bad;
#define T(call) do { fflush(stdout); pid_t p = fork(); if (!p) { errno = 0; long r = (long) (call); _exit(r == -1 && errno == EFAULT ? 0 : 1); } \
  int s = 0; waitpid(p, &s, 0); int ok = WIFEXITED(s) && WEXITSTATUS(s) == 0; bad += !ok; \
  printf("%s %s%s\n", ok ? "ok  " : "FAIL", #call, WIFSIGNALED(s) ? " (stopped the program)" : ""); } while (0)
int main(void) {
  const char *volatile none = 0; char b[64]; char *args[] = {"x", 0};
  T(chdir(none)); T(unlink(none)); T(rename(none, "/tmp/a")); T(rename("/tmp/a", none)); T(link(none, "/tmp/a")); T(link("/tmp", none));
  T(symlink(none, "/tmp/a")); T(symlink("/tmp", none)); T(readlink(none, b, 64)); T(truncate(none, 0)); T(chmod(none, 0644));
  T(chflags(none, 0)); T(utimes(none, 0)); T(execve(none, args, 0)); T(rmdir(none));
  T(mkdir(none, 0755)); T(stat(none, (struct stat *) b)); T(open(none, O_RDONLY)); T(access(none, 0));
  printf("%s\n", bad ? "FAILED" : "all right"); return bad != 0; }

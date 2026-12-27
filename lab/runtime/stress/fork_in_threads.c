// fork() from several threads while the others hold every lock there is. In the child only the forking thread lives, and what POSIX
// and libSystem's fork handlers promise it works: write, read, malloc, stdio locks, getpid, a second fork, a new thread's lock, exec.
#include "watch.h"
#include <dispatch/dispatch.h>
#include <signal.h>
#include <sys/wait.h>
extern char **environ;
static double until; static atomic_int over; static atomic_ulong forks, grand; static _Atomic double worst; static char *self; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER; static int prepared, parents, children;
static void before(void) { pthread_mutex_lock(&mu); prepared++; } static void parent(void) { parents++; pthread_mutex_unlock(&mu); } static void in_child(void) { children++; pthread_mutex_unlock(&mu); }
static void *busy(void *id) { int s = sit("busy"); unsigned r = 7 + (unsigned)(uintptr_t)id; char b[400]; void *k[32] = {0}; FILE *f = fopen("/dev/null", "w"); while (!over) { unsigned i = rnd(&r) % 32; free(k[i]); k[i] = malloc(rnd(&r) % 3000); snprintf(b, sizeof b, "%d %s %f", (int)i, getenv("PATH") ?: "", (double)r); if (f) fprintf(f, "%s\n", b); pthread_mutex_lock(&mu); pthread_mutex_unlock(&mu); time_t t = time(NULL); struct tm tm; localtime_r(&t, &tm); atomic_fetch_add(&seat[s].pulse, 1); if (r % 16 == 0) usleep(100); } rise(s); return NULL; }
static int child(pid_t father, int fd, unsigned key) { // 0, or the number of the step that failed
    if (getppid() != father) return 1; if (getpid() == father) return 2; for (int i = 0; i < 50; i++) { char *p = malloc(100 + i * 200); if (!p) return 3; memset(p, i, 100 + (size_t)i * 200); free(p); }
    char b[64]; if (snprintf(b, sizeof b, "%u", key) < 1) return 4; if (pthread_mutex_trylock(&mu)) return 5; pthread_mutex_unlock(&mu);
    if (key % 4 == 0) { pid_t g = fork(); if (g == 0) { char *p = malloc(77); free(p); _exit(p ? 21 : 22); } int st = 0; if (g < 0) return 6; pid_t w; while ((w = waitpid(g, &st, 0)) < 0 && errno == EINTR); if (w != g || !WIFEXITED(st) || WEXITSTATUS(st) != 21) return 7; }
    if (write(fd, &key, 4) != 4) return 8; if (key % 5 == 0) { char *a[] = {self, "exec", NULL}; execve(self, a, environ); return 9; } return 0;
}
static void *forker(void *id) {
    int s = sit("forker"); unsigned r = 13 * ((unsigned)(uintptr_t)id + 1);
    while (seconds() < until) {
        int p[2]; if (pipe(p)) { WRONG("pipe", "%s", strerror(errno)); break; } unsigned key = rnd(&r), got = 0; pid_t me = getpid(); at(s, "fork"); double b = seconds(); pid_t c = fork();
        if (c == 0) { alarm(40); _exit(child(me, p[1], key)); } double d = seconds() - b; if (d > worst) worst = d; close(p[1]); if (c < 0) { WRONG("fork", "%s", strerror(errno)); close(p[0]); continue; } forks++; if (key % 4 == 0) grand++;
        at(s, "read from the child"); ssize_t n; while ((n = read(p[0], &got, 4)) < 0 && errno == EINTR); if (n != 4 || got != key) WRONG("word-of-the-child", "%zd bytes, %u for %u", n, got, key); close(p[0]); at(s, "waitpid"); int st = 0; pid_t w; while ((w = waitpid(c, &st, 0)) < 0 && errno == EINTR); int want = key % 5 == 0 ? 33 : 0; if (w != c || !WIFEXITED(st) || WEXITSTATUS(st) != want) WRONG("child", "status 0x%x, wanted exit %d (exit n: step n failed; signal 14: it hung)", st, want);
    }
    rise(s); return NULL;
}
int main(int n, char **v) {
    if (n > 1) return 33;
    setenv("LIMIT", "60", 0); self = v[0]; watch(); pthread_atfork(before, parent, in_child); until = seconds() + budget(20); pthread_t t[4], b[3]; for (long i = 0; i < 3; i++) pthread_create(&b[i], NULL, busy, (void *)i); for (long i = 0; i < 4; i++) pthread_create(&t[i], NULL, forker, (void *)i); for (int i = 0; i < 4; i++) pthread_join(t[i], NULL); over = 1; for (int i = 0; i < 3; i++) pthread_join(b[i], NULL);
    note("forks", "%lu, %lu of them forked again; slowest fork %.2f s", forks, grand, worst); CHECK("fork-handlers", prepared == parents && prepared == (int)forks && !children, "prepare %d, parent %d, child-in-the-parent %d for %lu forks", prepared, parents, children, forks); return finish("every-forked-child-works");
}

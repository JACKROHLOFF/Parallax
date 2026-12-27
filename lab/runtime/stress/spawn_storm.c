// Programs that start programs, from several threads at once, while others churn memory and locks: every child gets exactly
// its input and its arguments, and its output, its error output and its status come back exact; its end is told once.
// build: -fblocks
#include "watch.h"
#include <dispatch/dispatch.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
static double until; static char *self; static atomic_int over; static atomic_ulong spawned, forked, signalled, told_ends, slow; static _Atomic double worst;
static unsigned sum(const unsigned char *p, size_t n) { unsigned h = 2166136261u; while (n--) h = (h ^ *p++) * 16777619u; return h; }
// the child: eats its input, says length and sum, goes with the wanted status or signal
static int child(char **v) {
    unsigned char b[70000]; size_t n = 0; ssize_t k; while ((k = read(0, b + n, sizeof b - n)) > 0) n += (size_t)k;
    printf("%s %zu %08x\n", v[2], n, sum(b, n)); fprintf(stderr, "err %s", v[2]); fflush(NULL);
    int code = atoi(v[3]); if (code < 0) { kill(getpid(), -code); pause(); } _exit(code);
}
static size_t slurp(int fd, char *b, size_t max) { size_t n = 0; for (;;) { ssize_t k = read(fd, b + n, max - n); if (k > 0) n += (size_t)k; else if (k == 0) break; else if (errno != EINTR) { WRONG("read", "%s", strerror(errno)); break; } } b[n] = 0; return n; }
static void one(int s, unsigned *r, int way, dispatch_queue_t q) {
    int in[2], out[2], err[2]; if (pipe(in) || pipe(out) || pipe(err)) { WRONG("pipe", "%s", strerror(errno)); return; }
    char id[24], code[12]; unsigned mark = rnd(r); snprintf(id, sizeof id, "%08x", mark);
    int want = mark % 7 == 0 ? -(mark % 2 ? SIGKILL : SIGTERM) : (int)(mark >> 8) % 256; snprintf(code, sizeof code, "%d", want);
    char *arg[] = {self, "child", id, code, NULL}; pid_t p = -1; double b = seconds();
    if (way == 0) {
        at(s, "posix_spawn"); posix_spawn_file_actions_t f; posix_spawnattr_t a; posix_spawn_file_actions_init(&f); posix_spawnattr_init(&a);
        posix_spawn_file_actions_adddup2(&f, in[0], 0); posix_spawn_file_actions_adddup2(&f, out[1], 1); posix_spawn_file_actions_adddup2(&f, err[1], 2);
        sigset_t none, all; sigemptyset(&none); sigfillset(&all); posix_spawnattr_setsigmask(&a, &none); posix_spawnattr_setsigdefault(&a, &all);
        posix_spawnattr_setflags(&a, POSIX_SPAWN_CLOEXEC_DEFAULT | POSIX_SPAWN_SETSIGMASK | POSIX_SPAWN_SETSIGDEF);
        int e = posix_spawn(&p, self, &f, &a, arg, environ); if (e) { WRONG("posix_spawn", "%s", strerror(e)); p = -1; }
        posix_spawn_file_actions_destroy(&f); posix_spawnattr_destroy(&a); atomic_fetch_add(&spawned, 1);
    } else {
        at(s, "fork"); p = fork();
        if (p == 0) { dup2(in[0], 0); dup2(out[1], 1); dup2(err[1], 2); for (int i = 3; i < 256; i++) close(i); execve(self, arg, environ); _exit(99); }
        if (p < 0) WRONG("fork", "%s", strerror(errno)); atomic_fetch_add(&forked, 1);
    }
    double d = seconds() - b; if (d > worst) worst = d; if (d > 5) atomic_fetch_add(&slow, 1);
    close(in[0]); close(out[1]); close(err[1]);
    if (p < 0) { close(in[1]); close(out[0]); close(err[0]); return; }
    dispatch_semaphore_t ended = NULL; dispatch_source_t d1 = NULL; __block atomic_int times = 0;
    if (way == 0 && mark & 16) {
        ended = dispatch_semaphore_create(0); d1 = dispatch_source_create(DISPATCH_SOURCE_TYPE_PROC, p, DISPATCH_PROC_EXIT, q);
        dispatch_source_set_event_handler(d1, ^{ atomic_fetch_add(&times, 1); dispatch_semaphore_signal(ended); }); dispatch_resume(d1);
    }
    unsigned char data[4096]; size_t n = rnd(r) % sizeof data; for (size_t i = 0; i < n; i++) data[i] = (unsigned char)rnd(r);
    at(s, "write to the child"); size_t w = 0; while (w < n) { ssize_t k = write(in[1], data + w, n - w); if (k > 0) w += (size_t)k; else if (errno != EINTR) { WRONG("write", "%s", strerror(errno)); break; } } close(in[1]);
    char o[200], e[200], wo[200], we[200]; at(s, "read its output"); slurp(out[0], o, 199); at(s, "read its error output"); slurp(err[0], e, 199); close(out[0]); close(err[0]);
    if (ended) { at(s, "its end through dispatch"); if (dispatch_semaphore_wait(ended, dispatch_time(DISPATCH_TIME_NOW, 10 * NSEC_PER_SEC))) WRONG("end-not-told", "child %s", id); else atomic_fetch_add(&told_ends, 1); }
    int st = 0; pid_t g; at(s, "waitpid"); while ((g = waitpid(p, &st, 0)) < 0 && errno == EINTR); if (g != p) WRONG("waitpid", "%d for %d: %s", g, p, strerror(errno));
    if (want >= 0 ? !WIFEXITED(st) || WEXITSTATUS(st) != want : !WIFSIGNALED(st) || WTERMSIG(st) != -want) WRONG("status", "child %s: 0x%x, wanted %d", id, st, want);
    snprintf(wo, sizeof wo, "%s %zu %08x\n", id, n, sum(data, n)); snprintf(we, sizeof we, "err %s", id);
    if (strcmp(o, wo)) WRONG("output", "\"%s\", wanted \"%s\"", o, wo); if (strcmp(e, we)) WRONG("error-output", "\"%s\", wanted \"%s\"", e, we);
    if (want < 0) atomic_fetch_add(&signalled, 1);
    if (ended) { dispatch_source_cancel(d1); if (times > 1) WRONG("end-told-twice", "%d", times); }
}
static void *starter(void *a) { long i = (long)a; int s = sit("start"); unsigned r = 991 * (unsigned)(i + 1); dispatch_queue_t q = dispatch_queue_create("ends", NULL); while (seconds() < until) one(s, &r, i % 3 == 2, q); rise(s); return NULL; }
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; static atomic_ulong churned;
static void *churner(void *a) { int s = sit("churn"); unsigned r = 5 + (unsigned)(uintptr_t)a; void *k[64] = {0}; while (!over) { unsigned i = rnd(&r) % 64; free(k[i]); k[i] = malloc(rnd(&r) % 9000 + 1); pthread_mutex_lock(&m); churned++; pthread_mutex_unlock(&m); atomic_fetch_add(&seat[s].pulse, 1); if (churned % 512 == 0) usleep(200); } for (int i = 0; i < 64; i++) free(k[i]); rise(s); return NULL; }
int main(int n, char **v) {
    if (n > 3 && !strcmp(v[1], "child")) return child(v);
    signal(SIGPIPE, SIG_IGN); self = v[0]; watch(); until = seconds() + budget(20); pthread_t t[6], c[2];
    for (long i = 0; i < 2; i++) pthread_create(&c[i], NULL, churner, (void *)i); for (long i = 0; i < 6; i++) pthread_create(&t[i], NULL, starter, (void *)i); for (int i = 0; i < 6; i++) pthread_join(t[i], NULL); over = 1; for (int i = 0; i < 2; i++) pthread_join(c[i], NULL);
    note("children", "%lu by posix_spawn, %lu by fork, %lu ended by a signal, %lu ends told by dispatch", spawned, forked, signalled, told_ends); note("slowest-start", "%.2f s, %lu over 5 s", worst, slow); note("churned", "%lu", churned);
    return finish("every-child-exact");
}

// posix_spawn() returns when its own child runs its program, whatever other children the process has: here another thread forks
// children that live for 8 s and never exec. (Darling's posix_spawn learns of the exec from a pipe; a fork in between keeps it open.)
#include "watch.h"
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
static atomic_int over; static atomic_ulong forks;
static void *forker(void *_) { pid_t p[24]; int n = 0; while (!over && n < 24) { p[n] = fork(); if (p[n] == 0) { sleep(8); _exit(0); } if (p[n] > 0) n++; forks++; } while (!over) usleep(10000); for (int i = 0; i < n; i++) { kill(p[i], SIGKILL); waitpid(p[i], NULL, 0); } return NULL; }
int main(int n, char **v) {
    if (n > 1) return 0;
    setenv("LIMIT", "40", 0); watch(); int s = sit("posix_spawn"), made = 0, held = 0; double worst = 0, until = seconds() + budget(12);
    while (seconds() < until) {
        over = 0; pthread_t t; unsigned long f0 = forks; pthread_create(&t, NULL, forker, NULL);
        do { char *arg[] = {v[0], "child", NULL}; pid_t p; double b = seconds(); int e = posix_spawn(&p, v[0], NULL, NULL, arg, environ); double d = seconds() - b; made++; if (e) { WRONG("spawn", "%s", strerror(e)); break; } waitpid(p, NULL, 0); if (d > worst) worst = d; if (d > 6) { held++; WRONG("posix_spawn-held", "returned after %.1f s, with children of another thread alive for 8 s", d); } atomic_fetch_add(&seat[s].pulse, 1); } while (forks < f0 + 24 && !held);
        over = 1; pthread_join(t, NULL); if (held) break;
    }
    note("spawns-beside-forks", "%d beside %lu forks, slowest %.2f s, held %d", made, forks, worst, held); return finish("spawn-waits-for-its-own-child-only");
}

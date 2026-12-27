// survive.h: a question program that outlives its questions. Each question has a number; one that crashes, hangs or raises where nobody catches is told as such, and the program starts itself again behind it. (Forking for each question
// doesn't do once AppKit runs.) Use: int main(int argc, char **argv) { SURVIVE(argc, argv, 5 /* seconds for each */); ... once per question: if (ASK("its name")) { printf(...); } ... }
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int survive_from, survive_now, survive_seconds; static char survive_name[300], *survive_program;
static void survive_next(int s)
{
    char line[400], from[20]; int n = snprintf(line, sizeof line, "%s: %s\n", survive_name, s == SIGALRM ? "HANGS" : s == SIGABRT ? "ABORTS" : "CRASHES"); write(1, line, n);
    snprintf(from, sizeof from, "%d", survive_now); sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, NULL); alarm(0);
    for (int i = 1; i < 32; i++) signal(i, SIG_DFL);
    for (int i = 3; i < 256; i++) close(i);
    execl(survive_program, survive_program, "--from", from, NULL); _exit(99);
}
static int survive_ask(const char *name) { if (survive_now++ < survive_from) return 0; snprintf(survive_name, sizeof survive_name, "%s", name); fflush(stdout); alarm(survive_seconds); return 1; }
static void survive_begin(int argc, char **argv, int seconds)
{
    char path[1024]; survive_program = strdup(realpath(argv[0], path) ?: argv[0]); survive_seconds = seconds; setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc > 2 && !strcmp(argv[1], "--from")) survive_from = atoi(argv[2]);
    int all[] = {SIGSEGV, SIGBUS, SIGABRT, SIGILL, SIGTRAP, SIGFPE, SIGSYS, SIGALRM};
    for (int i = 0; i < 8; i++) { struct sigaction a = {0}; a.sa_handler = survive_next; a.sa_flags = SA_NODEFER; sigaction(all[i], &a, NULL); }
}
#define SURVIVE(argc, argv, seconds) survive_begin(argc, argv, seconds)
#define ASK(name) survive_ask(name)
#define SURVIVED() (survive_from > 0)

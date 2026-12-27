// crashes.m: loaded into a Mac program (WATCH=crashes with drive.py, swiftapp.sh or mactest.sh), it prints where the program is when it crashes: the
// signal, the address it wanted, and the functions on the stack of that thread, as lines that begin with CRASH. It walks the frame pointers.
#include <dlfcn.h>
#include <objc/runtime.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ucontext.h>
#include <unistd.h>

static char *(*demangle)(const char *, size_t, char *, size_t *, uint32_t);

static void say(uintptr_t at, int number) {
    Dl_info info = {0};
    char line[1200];
    if (dladdr((void *) at, &info) && info.dli_fname) {
        const char *image = strrchr(info.dli_fname, '/'), *name = info.dli_sname ? info.dli_sname : "?";
        char *readable = demangle && strncmp(name, "$s", 2) == 0 ? demangle(name, strlen(name), NULL, NULL, 0) : NULL;
        snprintf(line, sizeof line, "CRASH %2d %-24s %.900s +%#lx\n", number, image ? image + 1 : info.dli_fname, readable ? readable : name, (long) (at - (uintptr_t) (info.dli_saddr ? info.dli_saddr : info.dli_fbase)));
    } else snprintf(line, sizeof line, "CRASH %2d %#lx\n", number, (long) at);
    write(1, line, strlen(line));
}

static void crashed(int number, siginfo_t *info, void *context) {
    static volatile int32_t times;
    if (__sync_fetch_and_add(&times, 1)) _exit(128 + number);
    ucontext_t *u = context;
#if defined(__arm64__)
    uintptr_t pc = u->uc_mcontext->__ss.__pc, fp = u->uc_mcontext->__ss.__fp, sp = u->uc_mcontext->__ss.__sp, link = u->uc_mcontext->__ss.__lr, x0 = u->uc_mcontext->__ss.__x[0], x1 = u->uc_mcontext->__ss.__x[1];
#else
    uintptr_t pc = u->uc_mcontext->__ss.__rip, fp = u->uc_mcontext->__ss.__rbp, sp = u->uc_mcontext->__ss.__rsp, link = *(uintptr_t *) sp, x0 = u->uc_mcontext->__ss.__rdi, x1 = u->uc_mcontext->__ss.__rsi;
#endif
    char line[400];
    fflush(stdout);
    snprintf(line, sizeof line, "CRASH signal %d (%s), wanted %p, first arguments %#lx %#lx\n", number, strsignal(number), info->si_addr, (long) x0, (long) x1);
    write(1, line, strlen(line));
    Dl_info at;
    // The name of the message, if the program died sending one to an object that is gone.
    if (dladdr((void *) pc, &at) && at.dli_sname && strstr(at.dli_sname, "objc_msgSend")) {
        snprintf(line, sizeof line, "CRASH while sending \"%.200s\"\n", (const char *) x1);
        write(1, line, strlen(line));
    }
    int n = 0;
    say(pc, n++);
    if (link > 0x1000) say(link - 1, n++);
    uintptr_t last = sp;
    while (n < 60 && fp >= last && fp - last < (8u << 20) && (fp & 7) == 0) {
        uintptr_t *frame = (uintptr_t *) fp;
        if (frame[1] < 0x1000) break;
        say(frame[1] - 1, n++);
        last = fp + 1;
        fp = frame[0];
    }
    signal(number, SIG_DFL);
    raise(number);
}

__attribute__((constructor)) static void start(void) {
    static char stack[1 << 16];
    demangle = dlsym(RTLD_DEFAULT, "swift_demangle");
    stack_t own = {.ss_sp = stack, .ss_size = sizeof stack};
    sigaltstack(&own, NULL);
    struct sigaction action = {.sa_sigaction = crashed, .sa_flags = SA_SIGINFO | SA_ONSTACK};
    int signals[] = {SIGSEGV, SIGBUS, SIGILL, SIGTRAP, SIGABRT, SIGFPE};
    for (int i = 0; i < 6; i++) sigaction(signals[i], &action, NULL);
}

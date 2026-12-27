// strictly.dylib: strict.h alone, for programs that aren't watched otherwise (Darling's own tests; factory-next/intelligence/strictly.py). WITNESS_STRICT=N[:SEED]. Its report comes first, then whatever the program would have done.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <pthread.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/param.h>
#include <unistd.h>
static void line(const char *what, uintptr_t at) {
    Dl_info in; char text[400]; const char *file = "?";
    if (dladdr((void *)at, &in) && in.dli_fname) { file = strrchr(in.dli_fname, '/'); file = file ? file + 1 : in.dli_fname; snprintf(text, sizeof text, "%s%s  %s + %lu\n", what, file, in.dli_sname ?: "?", (unsigned long)(at - (uintptr_t)(in.dli_sname ? in.dli_saddr : in.dli_fbase))); }
    else snprintf(text, sizeof text, "%s%#lx\n", what, (unsigned long)at);
    write(2, text, strlen(text));
}
#include "strict.h"
// STRICTLY_FOLLOW=SIZE: every retain (+), release (-) and putting into a pool (p) of the blocks of this size, with two callers each. For an object that is released once too often: strictly.py history pairs them.
static uint32_t follow; extern id objc_retain(id), objc_retainAutoreleasedReturnValue(id), objc_loadWeakRetained(id *); extern void objc_release(id);
__attribute__((always_inline)) static inline void followed(const char *what, const void *p, int skip) {
    if (!follow || !within(p) || startOf(slotOf(p)) != p || blocks[slotOf(p)].size != follow) return;
    uintptr_t by[FRAMES]; callers_(by, skip); Dl_info in; char text[600]; int n = snprintf(text, sizeof text, "FOLLOW %p %s", p, what);
    for (int i = 0; i < 3 && by[i] && n < (int)sizeof text; i++) n += snprintf(text + n, sizeof text - n, " | %s+%lu", dladdr((void *)by[i], &in) && in.dli_sname ? in.dli_sname : "?", (unsigned long)(by[i] - (uintptr_t)in.dli_saddr));
    if (n > (int)sizeof text - 2) n = sizeof text - 2; text[n++] = '\n'; write(2, text, n);
}
static id kept(id o) { followed("+", o, 1); __attribute__((musttail)) return objc_retain(o); }
static id keptBack(id o) { followed("+ (returned)", o, 1); __attribute__((musttail)) return objc_retainAutoreleasedReturnValue(o); }
static id keptWeak(id *o) { id r = objc_loadWeakRetained(o); followed("+ (weak)", r, 1); return r; }
static void left(id o) { followed("-", o, 1); __attribute__((musttail)) return objc_release(o); }
static id (*retainWas)(id, SEL); static id retainNow(id me, SEL s) { followed("+", me, 1); return retainWas(me, s); }
static void (*releaseWas)(id, SEL); static void releaseNow(id me, SEL s) { followed("-", me, 1); releaseWas(me, s); }
extern id objc_autorelease(id), objc_retainAutorelease(id), objc_autoreleaseReturnValue(id), objc_retainAutoreleaseReturnValue(id);
static id pooled(id o) { strictPooled(o); followed("p", o, 1); __attribute__((musttail)) return objc_autorelease(o); }
static id pooledToo(id o) { strictPooled(o); followed("+p", o, 1); __attribute__((musttail)) return objc_retainAutorelease(o); }
static id pooledBack(id o) { strictPooled(o); followed("p (returned)", o, 1); __attribute__((musttail)) return objc_autoreleaseReturnValue(o); }  // a jump: the runtime looks at who called
static id pooledBackToo(id o) { strictPooled(o); followed("+p (returned)", o, 1); __attribute__((musttail)) return objc_retainAutoreleaseReturnValue(o); }
__attribute__((used, section("__DATA,__interpose"))) static struct { const void *mine, *theirs; } pools[] = {{(const void *)pooled, (const void *)objc_autorelease}, {(const void *)kept, (const void *)objc_retain}, {(const void *)keptBack, (const void *)objc_retainAutoreleasedReturnValue}, {(const void *)keptWeak, (const void *)objc_loadWeakRetained}, {(const void *)left, (const void *)objc_release}, {(const void *)pooledToo, (const void *)objc_retainAutorelease},
    {(const void *)pooledBack, (const void *)objc_autoreleaseReturnValue}, {(const void *)pooledBackToo, (const void *)objc_retainAutoreleaseReturnValue}};
static id (*autoreleaseWas)(id, SEL); static id autoreleaseNow(id me, SEL s) { strictPooled(me); followed("p", me, 1); return autoreleaseWas(me, s); }
static void told(int number, siginfo_t *info, void *context) {
    if (!within(info->si_addr)) { signal(number, SIG_DFL); return; }  // not about memory that we gave out: the program ends as it would have
    ucontext_t *c = context;
#if defined(__x86_64__)
    uintptr_t at = c->uc_mcontext->__ss.__rip, f = c->uc_mcontext->__ss.__rbp, top = c->uc_mcontext->__ss.__rsp;
#else
    uintptr_t at = c->uc_mcontext->__ss.__pc, f = c->uc_mcontext->__ss.__fp, top = 0;
#endif
    write(2, "\nSTRICTLY\n", 10); line("   read by ", at); if (top) line("   on top ", *(uintptr_t *)top);
    for (int i = 0; i < 14 && f && !(f & 7); i++) { uintptr_t *p = (uintptr_t *)f; if (!p[1]) break; line("   from ", p[1]); uintptr_t n = p[0] & ~(1ul << 60); if (n <= f) break; f = n; }
    strictTell((uintptr_t)info->si_addr); write(2, "STRICTLY told\n", 14); _exit(138);
}
__attribute__((constructor)) static void start(void) {
    static char room[65536]; stack_t other = {.ss_sp = room, .ss_size = sizeof room}; sigaltstack(&other, NULL);
    struct sigaction a = {.sa_sigaction = told, .sa_flags = SA_SIGINFO | SA_ONSTACK}; sigaction(SIGSEGV, &a, NULL); sigaction(SIGBUS, &a, NULL); strictStart();
    if (getenv("STRICTLY_FOLLOW") && strictRoom) { follow = (uint32_t)atoi(getenv("STRICTLY_FOLLOW")); Class c = [NSObject class];
        retainWas = (void *)method_setImplementation(class_getInstanceMethod(c, @selector(retain)), (IMP)retainNow); releaseWas = (void *)method_setImplementation(class_getInstanceMethod(c, @selector(release)), (IMP)releaseNow); }
    if (strictRoom) autoreleaseWas = (void *)method_setImplementation(class_getInstanceMethod([NSObject class], @selector(autorelease)), (IMP)autoreleaseNow);
}

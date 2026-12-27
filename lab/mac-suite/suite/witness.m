// witness.m: rides in an app (DYLD_INSERT_LIBRARIES) and says what really happens in it, so that an app that looks right and one that does its work can be
// told apart. It knows no app. The driver (farm_look.py) asks through files in the folder WITNESS: it writes N.ask, the answer is N.json.
//   tree            every window with what is in it: texts, buttons, fields, pictures, tables, each with its place on the screen; the accessibility tree where a
//                   view draws its content itself (SwiftUI, web, toolkits)
//   menus           the menu bar as the app would show it now: title, action, on or off
//   press PATH      performs the menu item (its indexes, "1.0"), and says when it returned; "s0.1": of the first status item's menu; "s0": a click on the status item
//   status          the app's items in the menu bar's right half: what each shows, whether it has a menu or an action
//   open FILE       the event that the Finder sends for a document
//   web             every web view: the page's address and state, its size, the text to be seen, and the errors its scripts met (heard from the start of each page)
//   state           numbers that change when something happens: windows, undo, pasteboard, exceptions
//   settle          puts extra windows away again: sheets, panels, modal ones
//   explore FILE    every function of the app, once: explore.h
//   behind FILE     last of all: what macOS does behind steps that can't be taken here, their actions sent by hand: explore.h
//   stay, went, free  from now on what the app wants to open outside is told, not done; what that was; as before again
// Without being asked it writes to the app's stderr, each once: "WITNESS hollow -[X y]" when a method of Darling is called that is there but does nothing (the list
// hollow.txt, from compat/hollow.py), "WITNESS exception ..." when the app's event loop swallowed one, "WITNESS stall N ms" when the first thread didn't answer,
// "WITNESS error DOMAIN CODE by ..." when somebody makes an NSError (each kind from each place once: an app that gets one mostly goes on and says nothing),
// "WITNESS log error|fault by LIBRARY: ..." when a library or the app writes one to the system log (each place once): WebKit, for one, says only there why it ended a page,
// "WITNESS no symbol|library|class|protocol|service|device|value NAME | asked by ..." when somebody asks for a thing by its name and is told that there is none (byname.h; WITNESS_NAMES=0: not),
// "WITNESS message STYLE | TEXT | MORE | BUTTONS" when the app opens an alert,
// and when the app dies of a signal "WITNESS fault ..." with who called whom, in the step where it happens and without a second try.
// The driver's marks ("WITNESS step ...") lie between them, so each gap belongs to the step that met it.
#import <AppKit/AppKit.h>
// Not the variable of AppKit: a small program that starts the real one has no AppKit, and would not start with a name missing.
#define NSApp ((NSApplication *)witnessApp())
#import <objc/message.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <mach-o/dyld_images.h>
#include <mach/mach.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <execinfo.h>
#include <pthread.h>
#include <pthread/introspection.h>
#include <signal.h>
#include <sys/ucontext.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static id witnessApp(void) {
    static id *app;
    if (!app) app = (id *)dlsym(RTLD_DEFAULT, "NSApp");
    return app ? *app : nil;
}

static char folder[1024];
static NSMutableSet *atStart;  // the windows that were there before the first press
static int exceptions;

#define SAY(...) do { fprintf(stderr, "WITNESS " __VA_ARGS__); fputc('\n', stderr); } while (0)

// ---- who called whom ----

static uintptr_t loader;  // dyld itself, which dladdr() doesn't know; case.py names the function

static void place_(char *out, size_t size, uintptr_t at) {
    Dl_info in;
    if (!dladdr((void *)at, &in) || !in.dli_fname) { if (loader && at > loader && at < loader + (4 << 20)) snprintf(out, size, "dyld  %#lx", at - loader); else snprintf(out, size, "?  %#lx", at); return; }
    const char *file = strrchr(in.dli_fname, '/');
    if (in.dli_sname) snprintf(out, size, "%s  %s+%#lx", file ? file + 1 : in.dli_fname, in.dli_sname, at - (uintptr_t)in.dli_saddr);
    else snprintf(out, size, "%s  %#lx", file ? file + 1 : in.dli_fname, at - (uintptr_t)in.dli_fbase);
}

static void line(const char *before, uintptr_t at) {
    char text[700]; size_t n = strlcpy(text, before, sizeof(text));
    place_(text + n, sizeof(text) - n - 1, at);
    strlcat(text, "\n", sizeof(text));
    write(2, text, strlen(text));
}

// WITNESS_FREED=1: who gave a piece of memory back, for the deaths where something is used after that. The allocator tells about each call; the last ones are kept.
struct given { uintptr_t what, by[14]; };
enum { KEPT = 1 << 18 };
static struct given *given;
static unsigned long givenCount;

static void allocatorCalled(uint32_t type, uintptr_t zone, uintptr_t what, uintptr_t more, uintptr_t result, uint32_t skip) {
    if (!(type & 4) || !what) return;  // 4: memory given back; a realloc is both and has the old address in `what` as well
    struct given *g = &given[__atomic_fetch_add(&givenCount, 1, __ATOMIC_RELAXED) % KEPT];
    g->what = what;
    uintptr_t *frame = __builtin_frame_address(0);
    int i = 0;
    for (; i < 14 && frame && !((uintptr_t)frame & 7) && frame[1]; i++) {
        g->by[i] = frame[1];
        if (frame[0] <= (uintptr_t)frame) { i++; break; }
        frame = (uintptr_t *)frame[0];
    }
    for (; i < 14; i++) g->by[i] = 0;
}

static void watchFreed(void) {
    void (**logger)(uint32_t, uintptr_t, uintptr_t, uintptr_t, uintptr_t, uint32_t) = dlsym(RTLD_DEFAULT, "malloc_logger");
    if (!logger) { SAY("the allocator can't be watched"); return; }
    given = mmap(NULL, KEPT * sizeof(*given), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    *logger = allocatorCalled;
}

static void tellFreed(const char *name, uintptr_t value) {
    unsigned long n = givenCount;
    for (unsigned long back = 1; back <= n && back <= KEPT; back++) {
        struct given *g = &given[(n - back) % KEPT];
        if (value < g->what || value >= g->what + 64) continue;
        char text[120];
        snprintf(text, sizeof(text), "%s %#lx was given back %lu frees before, by\n", name, value, back);
        write(2, text, strlen(text));
        for (int i = 1; i < 14 && g->by[i]; i++) line("   ", g->by[i]);
        return;
    }
}

#if defined(__x86_64__)
static BOOL readable(uintptr_t p) {
    static int nowhere = -1;
    if (p < 0x10000 || p >> 47 || (p & 7)) return NO;
    if (nowhere < 0) { int ends[2]; if (pipe(ends)) return NO; fcntl(ends[1], F_SETFL, O_NONBLOCK); fcntl(ends[0], F_SETFL, O_NONBLOCK); nowhere = ends[1]; }
    return write(nowhere, (void *)p, 8) == 8;  // the kernel looks, so a bad address is an error and no fault
}

static void nameType(uintptr_t p, uintptr_t *seen, int *named) {
    struct text { const char *at; uintptr_t length; };
    struct text (*typeName)(const void *, bool) = dlsym(RTLD_DEFAULT, "swift_getTypeName");
    if (!typeName || *named >= 12 || !readable(p)) return;
    uintptr_t kind = *(uintptr_t *)p;
    if (kind < 0x200 || kind > 0x307 || !readable(p + 8)) return;
    if (kind <= 0x203 && !readable(*(uintptr_t *)(p + 8) & ~3ul)) return;  // a struct or an enum has its description next
    for (int i = 0; i < *named; i++) if (seen[i] == p) return;
    seen[(*named)++] = p;
    struct text t = typeName((void *)p, true);
    write(2, "   type ", 8);
    if (t.length > 3000) { write(2, t.at, 1500); write(2, " ... ", 5); write(2, t.at + t.length - 1500, 1500); }  // a view's outermost modifiers stand at the end
    else write(2, t.at, t.length);
    write(2, "\n", 1);
}
#endif

#include "strict.h"
static void tellRefusals(int most);  // byname.h

// Each line is out before the next address is looked at: if the stack itself is broken, what was readable of it is there.
static void fault(int number, siginfo_t *info, void *context) {
    ucontext_t *c = context;
#if defined(__x86_64__)
    uintptr_t at = c->uc_mcontext->__ss.__rip, frame = c->uc_mcontext->__ss.__rbp, top = c->uc_mcontext->__ss.__rsp, selector = c->uc_mcontext->__ss.__rsi;
#else
    uintptr_t at = c->uc_mcontext->__ss.__pc, frame = c->uc_mcontext->__ss.__fp, top = 0, selector = c->uc_mcontext->__ss.__x[1];
#endif
    char text[240];
    snprintf(text, sizeof(text), "\nWITNESS fault signal %d at %#lx%s\n", number, (uintptr_t)info->si_addr, pthread_main_np() ? "" : ", not in the first thread");
    write(2, text, strlen(text));
    line("at ", at);
    Dl_info in;
    if (dladdr((void *)at, &in) && in.dli_sname && !strncmp(in.dli_sname, "objc_msgSend", 12)) {
        write(2, "selector ", 9); write(2, (char *)selector, strnlen((char *)selector, 120)); write(2, "\n", 1);
    }
    // What the processor held: which of them is the bad address tells whether an object, a length or a table was wrong
#if defined(__x86_64__)
#define HELD(r) (unsigned long)c->uc_mcontext->__ss.__##r
    snprintf(text, sizeof(text), "registers rax %lx rbx %lx rcx %lx rdx %lx rdi %lx rsi %lx r8 %lx r9 %lx\n", HELD(rax), HELD(rbx), HELD(rcx), HELD(rdx), HELD(rdi), HELD(rsi), HELD(r8), HELD(r9));
    write(2, text, strlen(text));
    snprintf(text, sizeof(text), "registers r10 %lx r11 %lx r12 %lx r13 %lx r14 %lx r15 %lx rbp %lx rsp %lx\n", HELD(r10), HELD(r11), HELD(r12), HELD(r13), HELD(r14), HELD(r15), HELD(rbp), HELD(rsp));
    write(2, text, strlen(text));
#else
    for (int i = 0; i < 29; i += 8) {
        int n = snprintf(text, sizeof(text), "registers from x%d", i);
        for (int k = i; k < i + 8 && k < 29; k++) n += snprintf(text + n, sizeof(text) - n, " %lx", (unsigned long)c->uc_mcontext->__ss.__x[k]);
        write(2, text, n); write(2, "\n", 1);
    }
#endif
    if (top) line("top of the stack ", *(uintptr_t *)top);
    for (int i = 0; i < 40 && frame && !(frame & 7); i++) {
        uintptr_t *pair = (uintptr_t *)frame;
        if (!pair[1]) break;
        line("   ", pair[1]);
        uintptr_t next = pair[0] & ~(1ul << 60);  // Swift marks the frames of its asynchronous functions with this bit
        if (next <= frame) break;
        frame = next;
    }
    strictTell((uintptr_t)info->si_addr);
    if (given) {
        void (**logger)(uint32_t, uintptr_t, uintptr_t, uintptr_t, uintptr_t, uint32_t) = dlsym(RTLD_DEFAULT, "malloc_logger");
        *logger = NULL;
#if defined(__x86_64__)
#define TELL(r) tellFreed(#r, c->uc_mcontext->__ss.__##r);
        TELL(rdi) TELL(rsi) TELL(rdx) TELL(rcx) TELL(rax) TELL(rbx) TELL(r8) TELL(r9) TELL(r12) TELL(r13) TELL(r14) TELL(r15)
#else
        char name[8];
        for (int i = 0; i < 29; i++) { snprintf(name, sizeof(name), "x%d", i); tellFreed(name, c->uc_mcontext->__ss.__x[i]); }
#endif
    }
    tellRefusals(12);
    write(2, "WITNESS fault told\n", 19);
#if defined(__x86_64__)
    // A crash in Swift's runtime is mostly about a type: name the ones that the registers and the stack lead to. If that hangs or crashes itself, everything else has been said.
    if (dladdr((void *)at, &in) && in.dli_fname && (strstr(in.dli_fname, "libswift") || strstr(in.dli_fname, "SwiftUI") || strstr(in.dli_fname, "AttributeGraph"))) {
        signal(number, SIG_DFL);
        alarm(3);
        uintptr_t *stack = (uintptr_t *)top, seen[12] = {0};
        int named = 0;
        // Swift keeps the type at hand in one of these
        const uintptr_t held[] = {HELD(rbx), HELD(rsi), HELD(r12), HELD(r13), HELD(r14), HELD(r15)};
        for (int i = 0; i < 6; i++) nameType(held[i], seen, &named);
        for (int i = 0; i < 260 && named < 12; i++) nameType(stack[i], seen, &named);
        uintptr_t *args = (uintptr_t *)c->uc_mcontext->__ss.__r12;
        for (int i = 0; i < 4 && readable((uintptr_t)(args + i)); i++) { line("   given ", args[i]); nameType(args[i], seen, &named); }
        alarm(0);
    }
#endif
    signal(number, SIG_DFL);  // no system resets SIGTRAP and SIGILL by itself, whatever SA_RESETHAND says: a stopped Swift program would tell of the same fault without end
}

// Where the first thread is while it doesn't answer: "WITNESS stuck", then its calls. SIGINFO, which no app uses and which does nothing by itself.
static pthread_t first;

static void stuck(int number, siginfo_t *info, void *context) {
    int before = errno;
    ucontext_t *c = context;
#if defined(__x86_64__)
    uintptr_t at = c->uc_mcontext->__ss.__rip, frame = c->uc_mcontext->__ss.__rbp;
#else
    uintptr_t at = c->uc_mcontext->__ss.__pc, frame = c->uc_mcontext->__ss.__fp;
#endif
    write(2, "WITNESS stuck\n", 14);
    line("   ", at);
    for (int i = 0; i < 40 && frame && !(frame & 7); i++) {
        uintptr_t *pair = (uintptr_t *)frame;
        if (!pair[1]) break;
        line("   ", pair[1]);
        uintptr_t next = pair[0] & ~(1ul << 60);  // Swift marks the frames of its asynchronous functions with this bit
        if (next <= frame) break;
        frame = next;
    }
    errno = before;
}

static const int deadly[] = {SIGSEGV, SIGBUS, SIGILL, SIGTRAP, SIGABRT, SIGFPE, 0};

// Chromium gives every signal back to the system when it starts (content_main_runner), so its applications, Electron's too, died here without a word: Cra and Amie, "code 138" and nothing else.
// Who asks for the system's own way gets it, after we have told: fault() resets the signal and lets it happen again. The application is told that the system's way was set, as it would be.
static int sigactionAsked(int number, const struct sigaction *now, struct sigaction *was) {
    bool ours = false; for (const int *s = deadly; *s; s++) ours |= *s == number;
    struct sigaction mine = {.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESETHAND}; mine.sa_sigaction = fault;
    int r = sigaction(number, ours && now && !(now->sa_flags & SA_SIGINFO) && now->sa_handler == SIG_DFL ? &mine : now, was);
    if (!r && was && was->sa_sigaction == fault) { memset(was, 0, sizeof *was); was->sa_handler = SIG_DFL; }
    return r;
}

static void (*signalAsked(int number, void (*now)(int)))(int) {
    struct sigaction a = {.sa_flags = SA_RESTART}, was; a.sa_handler = now;
    for (const int *s = deadly; *s; s++) if (*s == number && now == SIG_DFL) return sigactionAsked(number, &a, &was) ? SIG_ERR : was.sa_handler;
    void (*r)(int) = signal(number, now); return r == (void (*)(int))fault ? SIG_DFL : r;
}

__attribute__((used, section("__DATA,__interpose"))) static struct { const void *mine, *theirs; } askedForSignals[] = {{(const void *)sigactionAsked, (const void *)sigaction}, {(const void *)signalAsked, (const void *)signal}};

// A thread whose stack is full has no room to tell of it: the system gives only the first one a second stack, and Darling ends the program 4 microseconds after the fault (cmux, seen in the
// kernel's record of signals). So every thread gets one, unless it sets its own later.
static pthread_introspection_hook_t hookBefore;
#define SPARE (64 * 1024)
static pthread_key_t spareKey;
static void giveBack(void *at) { stack_t none = {.ss_flags = SS_DISABLE}, now; if (!sigaltstack(NULL, &now) && now.ss_sp == at) sigaltstack(&none, NULL); munmap(at, SPARE); }
static void threadHook(unsigned event, pthread_t thread, void *address, size_t size) {
    if (event == PTHREAD_INTROSPECTION_THREAD_START) {
        stack_t now; void *at;
        if (!sigaltstack(NULL, &now) && (now.ss_flags & SS_DISABLE) && (at = mmap(NULL, SPARE, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0)) != MAP_FAILED) {
            stack_t other = {.ss_sp = at, .ss_size = SPARE};
            if (sigaltstack(&other, NULL)) munmap(at, SPARE); else pthread_setspecific(spareKey, at);
        }
    }
    if (hookBefore) hookBefore(event, thread, address, size);
}

static void watchFaults(void) {
    task_dyld_info_data_t about; mach_msg_type_number_t n = TASK_DYLD_INFO_COUNT;
    if (!task_info(mach_task_self(), TASK_DYLD_INFO, (task_info_t)&about, &n) && about.all_image_info_addr) loader = (uintptr_t)((const struct dyld_all_image_infos *)about.all_image_info_addr)->dyldImageLoadAddress;
    if (!pthread_key_create(&spareKey, giveBack)) hookBefore = pthread_introspection_hook_install(threadHook);
    static char spare[64 * 1024];
    stack_t other = {.ss_sp = spare, .ss_size = sizeof(spare)};
    sigaltstack(&other, NULL);
    struct sigaction a = {.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESETHAND};  // it happens again after the return, then it ends the app as it would have
    struct sigaction where = {.sa_flags = SA_SIGINFO | SA_RESTART};
    where.sa_sigaction = stuck;
    sigaction(SIGINFO, &where, NULL);
    a.sa_sigaction = fault;
    for (const int *s = deadly; *s; s++) sigaction(*s, &a, NULL);
}

// Where an exception came from: the first callers that aren't the machinery of exceptions.
static NSString *thrower(NSException *e) {
    NSMutableArray *names = [NSMutableArray array];
    for (NSNumber *n in [e callStackReturnAddresses]) {
        char text[500]; place_(text, sizeof(text), [n unsignedLongValue]);
        if (strstr(text, "exception") || strstr(text, "Exception") || strstr(text, "libobjc") || strstr(text, "witness.dylib")) continue;
        [names addObject:@(text)];
        if ([names count] == 5) break;
    }
    return [names componentsJoinedByString:@" < "];
}

// ---- errors that somebody was given ----

static id (*errorWas)(id, SEL, NSString *, NSInteger, NSDictionary *);
static id errorInit(id self, SEL _cmd, NSString *domain, NSInteger code, NSDictionary *info) {
    enum { MOST = 150, DEEP = 14 };
    static uintptr_t seen[MOST][3];
    static int count;
    static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    static __thread int inside;
    if (!inside && count < MOST) {
        inside = 1;
        void *stack[DEEP];
        int deep = backtrace(stack, DEEP), first = 1, fresh = 1;
        Dl_info in;
        // Past this function and NSError's own ones: who made it.
        while (first < deep - 1 && dladdr(stack[first], &in) && in.dli_sname && (strstr(in.dli_sname, "NSError") || strstr(in.dli_sname, "errorInit"))) first++;
        uintptr_t place = (uintptr_t)stack[first], key = [domain hash];
        pthread_mutex_lock(&lock);
        for (int i = 0; i < count && fresh; i++) fresh = !(seen[i][0] == place && seen[i][1] == key && seen[i][2] == (uintptr_t)code);
        fresh = fresh && count < MOST;
        if (fresh) { seen[count][0] = place; seen[count][1] = key; seen[count++][2] = (uintptr_t)code; }
        pthread_mutex_unlock(&lock);
        if (fresh) {
            char text[1800] = "";
            for (int i = first; i < deep && i < first + 4; i++) {
                char one[420]; place_(one, sizeof(one), (uintptr_t)stack[i]);
                if (i > first) strlcat(text, " < ", sizeof(text));
                strlcat(text, one, sizeof(text));
            }
            if (strstr(text, "CALLING_SOME_+initialize_METHOD")) goto over; // an error that a class keeps ready for later: nobody got it
            id about = [info objectForKey:@"NSFilePath"] ?: [info objectForKey:@"NSURL"] ?: [info objectForKey:@"NSLocalizedDescription"] ?: [info objectForKey:@"NSDebugDescription"];
            SAY("error %s %ld by %s | %.200s", [domain UTF8String] ?: "?", (long)code, text, [[about description] UTF8String] ?: "");
        }
    over:
        inside = 0;
    }
    return errorWas(self, _cmd, domain, code, info);
}

static void watchErrors(void) {
    Method m = class_getInstanceMethod(objc_getClass("NSError"), @selector(initWithDomain:code:userInfo:));
    if (m) errorWas = (void *)method_setImplementation(m, (IMP)errorInit);
}

// ---- methods that are there and do nothing ----

struct entry { void *go; void *was; const char *name; };
static struct entry *entries;
static size_t entryCount;

// `registers`: those of the call as the slow way below saved them; a setter's value is the third.
__attribute__((used)) void witnessNote(struct entry *e, const uintptr_t *registers) {
    if (e->name[0] == '~') {  // kept, but nobody looks at it
        uintptr_t v = registers[2];
        if (v < 0x10000) SAY("kept %s %ld", e->name + 1, (long)v);
        else SAY("kept %s ...", e->name + 1);
    } else SAY("hollow %s", e->name);
    e->go = e->was;
}

// Every register that can hold an argument stays as it is; r11 (x16) is free between caller and callee by the calling convention.
#if defined(__x86_64__)
__asm__(".text\n.globl _witnessSlow\n_witnessSlow:\n"
        "pushq %rbp\nmovq %rsp, %rbp\nandq $-16, %rsp\nsubq $208, %rsp\n"
        "movq %rdi, 0(%rsp)\nmovq %rsi, 8(%rsp)\nmovq %rdx, 16(%rsp)\nmovq %rcx, 24(%rsp)\nmovq %r8, 32(%rsp)\nmovq %r9, 40(%rsp)\nmovq %rax, 48(%rsp)\nmovq %r11, 56(%rsp)\n"
        "movups %xmm0, 64(%rsp)\nmovups %xmm1, 80(%rsp)\nmovups %xmm2, 96(%rsp)\nmovups %xmm3, 112(%rsp)\nmovups %xmm4, 128(%rsp)\nmovups %xmm5, 144(%rsp)\nmovups %xmm6, 160(%rsp)\nmovups %xmm7, 176(%rsp)\n"
        "movq %r11, %rdi\nmovq %rsp, %rsi\ncallq _witnessNote\n"
        "movups 176(%rsp), %xmm7\nmovups 160(%rsp), %xmm6\nmovups 144(%rsp), %xmm5\nmovups 128(%rsp), %xmm4\nmovups 112(%rsp), %xmm3\nmovups 96(%rsp), %xmm2\nmovups 80(%rsp), %xmm1\nmovups 64(%rsp), %xmm0\n"
        "movq 56(%rsp), %r11\nmovq 48(%rsp), %rax\nmovq 40(%rsp), %r9\nmovq 32(%rsp), %r8\nmovq 24(%rsp), %rcx\nmovq 16(%rsp), %rdx\nmovq 8(%rsp), %rsi\nmovq 0(%rsp), %rdi\n"
        "movq %rbp, %rsp\npopq %rbp\njmpq *8(%r11)\n");
enum { STUB = 16 };
static void writeStub(uint8_t *at, struct entry *e) {  // movabs r11, e; jmp [r11]
    at[0] = 0x49; at[1] = 0xBB; memcpy(at + 2, &e, 8); at[10] = 0x41; at[11] = 0xFF; at[12] = 0x23;
}
#elif defined(__arm64__)
__asm__(".text\n.globl _witnessSlow\n.p2align 2\n_witnessSlow:\n"
        "stp x29, x30, [sp, #-16]!\nmov x29, sp\nsub sp, sp, #208\n"
        "stp x0, x1, [sp]\nstp x2, x3, [sp, #16]\nstp x4, x5, [sp, #32]\nstp x6, x7, [sp, #48]\nstp x8, x16, [sp, #64]\n"
        "stp q0, q1, [sp, #80]\nstp q2, q3, [sp, #112]\nstp q4, q5, [sp, #144]\nstp q6, q7, [sp, #176]\n"
        "mov x0, x16\nmov x1, sp\nbl _witnessNote\n"
        "ldp q6, q7, [sp, #176]\nldp q4, q5, [sp, #144]\nldp q2, q3, [sp, #112]\nldp q0, q1, [sp, #80]\n"
        "ldp x8, x16, [sp, #64]\nldp x6, x7, [sp, #48]\nldp x4, x5, [sp, #32]\nldp x2, x3, [sp, #16]\nldp x0, x1, [sp]\n"
        "add sp, sp, #208\nldp x29, x30, [sp], #16\nldr x17, [x16, #8]\nbr x17\n");
enum { STUB = 24 };
static void writeStub(uint8_t *at, struct entry *e) {  // ldr x16, #16; ldr x17, [x16]; br x17; nop; e
    const uint32_t code[4] = { 0x58000090, 0xF9400211, 0xD61F0220, 0xD503201F };
    memcpy(at, code, 16); memcpy(at + 16, &e, 8);
}
#endif
extern void witnessSlow(void);

// hollow.txt: lines "-[Class selector]", with a ~ before it for a property that is kept but has no effect (compat/shape/inert.py). Methods that the app or a category of its own replaced are left alone: only what lies in a library of the system counts.
static void watchHollow(void) {
    static NSMutableSet *done;
    static uint8_t *stubs;
    static size_t room, used;
    char path[1100];
    snprintf(path, sizeof(path), "%s/hollow.txt", folder);
    FILE *f = fopen(path, "r");
    if (!f) return;
    if (!done) done = [NSMutableSet new];
    char line[600];
    while (fgets(line, sizeof(line), f)) {
        line[strcspn(line, "\n")] = 0;
        char *space = strchr(line, ' '), *begin = line + (line[0] == '~');
        if (!space || strlen(line) < 6) continue;
        *space = 0;
        Class c = objc_getClass(begin + 2);
        *space = ' ';
        if (!c) continue;
        NSString *key = @(line);
        if ([done containsObject:key]) continue;
        [done addObject:key];
        char selector[400];
        snprintf(selector, sizeof(selector), "%s", space + 1);
        selector[strlen(selector) - 1] = 0;
        Class at = begin[0] == '+' ? object_getClass(c) : c;
        Method m = class_getInstanceMethod(at, sel_registerName(selector));
        if (!m || m == class_getInstanceMethod(class_getSuperclass(at), sel_registerName(selector))) continue;
        IMP was = method_getImplementation(m);
        Dl_info info;
        if (!dladdr((void *)was, &info) || !info.dli_fname || (strncmp(info.dli_fname, "/System/", 8) && strncmp(info.dli_fname, "/usr/lib/", 9))) continue;
        if (used + STUB > room) {
            room = 1 << 16; used = 0;
            stubs = mmap(NULL, room, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANON, -1, 0);
            if (stubs == MAP_FAILED) { room = 0; SAY("no memory for stubs"); break; }
        }
        struct entry *e = calloc(1, sizeof(*e));
        e->go = (void *)witnessSlow; e->was = (void *)was; e->name = strdup(line);
        writeStub(stubs + used, e);
        __builtin___clear_cache((char *)stubs + used, (char *)stubs + used + STUB);
        method_setImplementation(m, (IMP)(stubs + used));
        used += STUB; entryCount++;
    }
    fclose(f);
}

// ---- what is there to see ----

static NSString *some(id text) {
    if ([text isKindOfClass:[NSAttributedString class]]) text = [text string];
    if (![text isKindOfClass:[NSString class]]) return nil;
    return [text length] > 160 ? [text substringToIndex:160] : text;
}

static NSArray *place(NSRect r) {  // on the screen, from the top left, as the pictures have it
    CGFloat top = NSMaxY([[[objc_getClass("NSScreen") screens] firstObject] frame]);
    if (!(fabs(r.origin.x) < 1e6 && fabs(r.origin.y) < 1e6 && r.size.width < 1e6 && r.size.height < 1e6)) return @[@0, @0, @0, @0];
    return @[@(round(r.origin.x)), @(round(top - NSMaxY(r))), @(round(r.size.width)), @(round(r.size.height))];
}

static BOOL is(id o, const char *name) { Class c = objc_getClass(name); return c && [o isKindOfClass:c]; }

static void accessible(id element, NSMutableArray *out, int depth) {
    if (depth > 24 || out.count > 700) return;
    @try {
        NSArray *children = [element respondsToSelector:@selector(accessibilityChildren)] ? [element accessibilityChildren] : nil;
        for (id child in [children isKindOfClass:[NSArray class]] ? children : @[]) {
            if (is(child, "NSView") && !is(child, "NSHostingView")) continue;  // has its own turn
            NSString *role = [child respondsToSelector:@selector(accessibilityRole)] ? [child accessibilityRole] : nil, *label = [child respondsToSelector:@selector(accessibilityLabel)] ? some([child accessibilityLabel]) : nil;
            id value = [child respondsToSelector:@selector(accessibilityValue)] ? [child accessibilityValue] : nil;
            NSRect frame = [child respondsToSelector:@selector(accessibilityFrame)] ? [child accessibilityFrame] : NSZeroRect;
            NSString *text = some(value) ?: label;
            if (text.length || role) [out addObject:@{@"class": @(object_getClassName(child)), @"kind": [role isEqual:@"AXStaticText"] ? @"text" : role ?: @"?", @"text": text ?: @"", @"at": place(frame), @"accessible": @YES}];
            accessible(child, out, depth + 1);
        }
    } @catch (NSException *e) { SAY("exception in the accessibility tree: %s", e.reason.UTF8String); }
}

static void look(NSView *v, NSMutableArray *out, int depth) {
    if (depth > 60 || out.count > 700 || [v isHidden]) return;
    NSRect seen = NSIntersectionRect([v visibleRect], [v bounds]);  // since macOS 14 what is visible of a view that doesn't clip may lie outside of it
    BOOL there = seen.size.width >= 1 && seen.size.height >= 1 && [v alphaValue] > 0.05;
    if (there) {
        NSMutableDictionary *d = [NSMutableDictionary dictionary];
        @try {
            if (is(v, "NSTextView")) {
                d[@"kind"] = @"textview"; d[@"text"] = some([(NSTextView *)v string]) ?: @""; d[@"length"] = @([[(NSTextView *)v string] length]); d[@"editable"] = @([(NSTextView *)v isEditable]);
            } else if (is(v, "NSTextField")) {
                NSTextField *t = (id)v;
                d[@"kind"] = [t isEditable] ? @"field" : @"text"; d[@"text"] = is(t, "NSSecureTextField") ? @"" : some([t stringValue]) ?: @""; d[@"editable"] = @([t isEditable]);
                NSTextFieldCell *cell = [t cell];
                if (![t isEditable] && [cell lineBreakMode] == NSLineBreakByClipping && ![cell wraps]) d[@"wants"] = @(ceil([cell cellSize].width));
            } else if (is(v, "NSPopUpButton")) { d[@"kind"] = @"popup"; d[@"text"] = some([(NSPopUpButton *)v titleOfSelectedItem]) ?: @""; d[@"items"] = @([(NSPopUpButton *)v numberOfItems]);
            } else if (is(v, "NSButton")) {
                NSButton *b = (id)v; NSCellImagePosition p = [b imagePosition];
                d[@"kind"] = @"button"; d[@"text"] = p == NSImageOnly ? @"" : some([b title]) ?: @""; d[@"picture"] = @([b image] != nil && p != NSNoImage);
                if ([b action]) d[@"action"] = @(sel_getName([b action]));
            } else if (is(v, "NSImageView")) { d[@"kind"] = @"picture"; d[@"picture"] = @([(NSImageView *)v image] != nil);
            } else if (is(v, "NSTableView")) {
                NSTableView *t = (id)v; NSRange r = [t rowsInRect:[t visibleRect]];
                d[@"kind"] = @"table"; d[@"rows"] = @([t numberOfRows]); d[@"shown"] = @(r.length);
            } else if (is(v, "NSControl")) d[@"kind"] = @"control";
            else if (![[v subviews] count]) d[@"kind"] = @"view";
            if (d[@"kind"]) {
                if (is(v, "NSControl")) d[@"on"] = @([(NSControl *)v isEnabled]);
                d[@"class"] = @(object_getClassName(v));
                NSRect all = [v convertRect:seen toView:nil];
                d[@"at"] = place([[v window] convertRectToScreen:all]);
                [out addObject:d];
            }
        } @catch (NSException *e) { SAY("exception while looking at %s: %s", object_getClassName(v), e.reason.UTF8String); }
        const char *name = object_getClassName(v);
        if (strstr(name, "HostingView") || strstr(name, "WebView") || (![[v subviews] count] && !d[@"text"] && !is(v, "NSControl"))) accessible(v, out, 0);
    }
    for (NSView *c in [[v subviews] copy]) look(c, out, depth + 1);
}

static NSDictionary *tree(void) {
    NSMutableArray *windows = [NSMutableArray array];
    for (NSWindow *w in [[NSApp windows] copy]) {
        if (![w isVisible]) continue;
        NSMutableArray *in = [NSMutableArray array];
        look([[w contentView] superview] ?: [w contentView], in, 0);
        NSMutableDictionary *d = [@{@"number": @([w windowNumber]), @"title": some([w title]) ?: @"", @"class": @(object_getClassName(w)), @"at": place([w frame]), @"key": @([w isKeyWindow]), @"main": @([w isMainWindow]), @"level": @([w level]),
                                    @"modal": @([NSApp modalWindow] == w), @"sheet": @([w isSheet]), @"small": @([w isMiniaturized]), @"full": @(([w styleMask] & NSWindowStyleMaskFullScreen) != 0), @"bare": @(!([w styleMask] & NSWindowStyleMaskTitled)), @"in": in} mutableCopy];
        id document = [[w windowController] document];
        if (document) d[@"document"] = [[document fileURL] path] ?: @"(new)";
        id first = [w firstResponder];
        if (first) d[@"first"] = @(object_getClassName(first));
        if (is(first, "NSText")) d[@"first text"] = some([(NSText *)first string]) ?: @"";
        [windows addObject:d];
    }
    return @{@"windows": windows};
}

// ---- the menu bar ----

static void list(NSMenu *menu, NSString *path, NSString *names, NSMutableArray *out) {
    // Darling fills the Window and the View menu when they open, and this is what opening does there; on macOS they are full by now (compat/asked/menu-filled-when.m).
    SEL opening = sel_registerName("_updateWithoutSubmenus");
    @try { [menu update]; if ([menu respondsToSelector:opening]) ((void (*)(id, SEL))objc_msgSend)(menu, opening); } @catch (NSException *e) { SAY("exception in a menu's update: %s", e.reason.UTF8String); }
    NSArray *items = [menu itemArray];
    for (NSUInteger i = 0; i < items.count && out.count < 600; i++) {
        NSMenuItem *item = items[i];
        if ([item isSeparatorItem] || [item isHidden]) continue;
        NSString *here = path.length ? [NSString stringWithFormat:@"%@.%lu", path, i] : [NSString stringWithFormat:@"%lu", i], *name = names.length ? [NSString stringWithFormat:@"%@ > %@", names, some([item title]) ?: @""] : some([item title]) ?: @"";
        if ([item hasSubmenu]) list([item submenu], here, name, out);
        else [out addObject:@{@"path": here, @"name": name, @"action": [item action] ? @(sel_getName([item action])) : @"", @"on": @([item isEnabled]), @"key": [item keyEquivalent] ?: @"", @"mark": @([item state])}];
    }
}

// The app's items are noted when they are made and taken away: what a menu bar looks like inside is different in Darling and in macOS.
static NSMutableArray *itemsMade;
static id (*itemWas)(id, SEL, CGFloat);
static void (*itemGone)(id, SEL, id);
static id itemMade(id self, SEL _cmd, CGFloat length) { id item = itemWas(self, _cmd, length); if (item) @synchronized (itemsMade) { [itemsMade addObject:item]; } return item; }
static void itemRemoved(id self, SEL _cmd, id item) { if (item) @synchronized (itemsMade) { [itemsMade removeObjectIdenticalTo:item]; } itemGone(self, _cmd, item); }
static void watchStatusItems(void) {
    Class c = objc_getClass("NSStatusBar"); Method made = class_getInstanceMethod(c, @selector(statusItemWithLength:)), gone = class_getInstanceMethod(c, @selector(removeStatusItem:));
    if (!made || !gone) return;
    itemsMade = [NSMutableArray new]; itemWas = (void *)method_setImplementation(made, (IMP)itemMade); itemGone = (void *)method_setImplementation(gone, (IMP)itemRemoved);
}
// What the app says and asks in alerts: each is told in the log, with its text, so that "it opened a window" isn't taken for "it works" when the window says that it can't. The driver answers the harmless ones.
static NSMutableArray *alertsOpen;
static NSInteger (*alertRun)(id, SEL);
static void (*alertSheet)(id, SEL, id, void (^)(NSInteger));
static NSString *oneLine(NSString *s) { return [[(s ?: @"") componentsSeparatedByCharactersInSet:[NSCharacterSet newlineCharacterSet]] componentsJoinedByString:@" "]; }
static NSDictionary *alertTold(NSAlert *a) {
    NSMutableArray *names = [NSMutableArray array];
    for (NSButton *b in [a buttons]) [names addObject:oneLine([b title])];
    return @{@"style": @([a alertStyle]), @"text": oneLine([a messageText]), @"more": oneLine([a informativeText]), @"buttons": names};
}
static void alertOpens(NSAlert *a) {
    @try {
        NSDictionary *d = alertTold(a);
        SAY("message %d | %s | %s | %s", [d[@"style"] intValue], [d[@"text"] UTF8String], [d[@"more"] UTF8String], [[d[@"buttons"] componentsJoinedByString:@" / "] UTF8String]);
        @synchronized (alertsOpen) { [alertsOpen addObject:a]; }
    } @catch (NSException *e) { SAY("message that can't be read: %s", e.reason.UTF8String); }
}
static void alertCloses(NSAlert *a) { @synchronized (alertsOpen) { [alertsOpen removeObjectIdenticalTo:a]; } }
static NSInteger alertRuns(id self, SEL _cmd) { alertOpens(self); @try { return alertRun(self, _cmd); } @finally { alertCloses(self); } }
static void alertRunsAsSheet(id self, SEL _cmd, id window, void (^then)(NSInteger)) {
    if (!window) { alertSheet(self, _cmd, window, then); return; }  // goes on to -runModal by itself
    alertOpens(self); alertSheet(self, _cmd, window, ^(NSInteger code) { alertCloses(self); if (then) then(code); });
}
static void watchAlerts(void) {
    Class c = objc_getClass("NSAlert"); Method run = class_getInstanceMethod(c, @selector(runModal)), sheet = class_getInstanceMethod(c, @selector(beginSheetModalForWindow:completionHandler:));
    alertsOpen = [NSMutableArray new];
    if (run) alertRun = (void *)method_setImplementation(run, (IMP)alertRuns);
    if (sheet) alertSheet = (void *)method_setImplementation(sheet, (IMP)alertRunsAsSheet);
}
static NSAlert *alertOpen(void) { @synchronized (alertsOpen) { return [[[alertsOpen lastObject] retain] autorelease]; } }
static BOOL alertReply(NSString *title) {
    for (NSButton *b in [alertOpen() buttons]) if ([oneLine([b title]) isEqual:title]) { [b performClick:nil]; return YES; }
    return NO;
}

static NSArray *statusItems(void) { @synchronized (itemsMade) { return [[itemsMade copy] autorelease] ?: @[]; } }

static NSMenu *statusMenu(NSStatusItem *item) {
    NSMenu *menu = [item menu];
    id delegate = [menu delegate];
    if ([delegate respondsToSelector:@selector(menuNeedsUpdate:)]) [delegate menuNeedsUpdate:menu];  // many build it only when it is about to open
    return menu;
}

static NSArray *status(void) {
    NSMutableArray *out = [NSMutableArray array];
    for (NSStatusItem *item in statusItems()) {
        NSStatusBarButton *b = [item button];
        NSImage *picture = [b image];
        NSSize size = picture ? [picture size] : NSZeroSize;
        [out addObject:@{@"title": some([b title]) ?: @"", @"picture": @[@(size.width), @(size.height)], @"view": @([item view] != nil), @"visible": @([item isVisible]), @"menu": @([statusMenu(item) numberOfItems]),
                         @"action": [b action] ? NSStringFromSelector([b action]) : @""}];
    }
    return out;
}

static void press(NSString *path) {
    NSMenu *menu = [NSApp mainMenu];
    NSMutableArray *parts = [[path componentsSeparatedByString:@"."] mutableCopy];
    if ([path hasPrefix:@"s"]) {
        NSArray *items = statusItems();
        NSUInteger n = [[parts[0] substringFromIndex:1] integerValue];
        if (n >= items.count) return;
        [parts removeObjectAtIndex:0];
        if (!parts.count) {
            // As the desktop's panel does it: the mouse event reaches the program's own views, handlers and the action. Without that way
            // (an older Darling, macOS) the action alone.
            NSStatusBarButton *b = [items[n] button];
            SEL click = sel_registerName("_sendActionForClick:");
            if ([items[n] respondsToSelector:click]) ((void (*)(id, SEL, BOOL))objc_msgSend)(items[n], click, NO);
            else if ([b action]) [NSApp sendAction:[b action] to:[b target] from:b];
            return;
        }
        menu = statusMenu(items[n]);
    }
    for (NSUInteger i = 0; i < parts.count; i++) {
        NSInteger n = [parts[i] integerValue];
        if (n >= [menu numberOfItems]) return;
        if (i == parts.count - 1) [menu performActionForItemAtIndex:n];
        else menu = [[menu itemAtIndex:n] submenu];
    }
}

// ---- the rest ----

static void openFile(NSString *file) {
    NSAppleEventDescriptor *me = [NSAppleEventDescriptor currentProcessDescriptor], *event = [NSAppleEventDescriptor appleEventWithEventClass:'aevt' eventID:'odoc' targetDescriptor:me returnID:-1 transactionID:0],
                           *files = [NSAppleEventDescriptor listDescriptor];
    [files insertDescriptor:[NSAppleEventDescriptor descriptorWithFileURL:[NSURL fileURLWithPath:file]] atIndex:1];
    [event setParamDescriptor:files forKeyword:'----'];
    AppleEvent reply = { typeNull, NULL };
    OSErr err = [[NSAppleEventManager sharedAppleEventManager] dispatchRawAppleEvent:[event aeDesc] withRawReply:&reply handlerRefCon:0];
    if (err) SAY("the open event was refused: %d", err);
    // Who took it, and what came of it: a document without a window is not the same failure as no document
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
        NSDocumentController *controller = [NSDocumentController sharedDocumentController];
        id delegate = [NSApp delegate];
        SAY("opened: controller %s, delegate %s%s%s%s, documents %lu", object_getClassName(controller), delegate ? object_getClassName(delegate) : "none",
            [delegate respondsToSelector:@selector(application:openURLs:)] ? " openURLs" : "", [delegate respondsToSelector:@selector(application:openFiles:)] ? " openFiles" : "",
            [delegate respondsToSelector:@selector(application:openFile:)] ? " openFile" : "", (unsigned long)controller.documents.count);
        NSString *type = [controller typeForContentsOfURL:[NSURL fileURLWithPath:file] error:NULL];
        SAY("opened: its type is %s, the class for it %s", type.UTF8String ?: "unknown", type && [controller documentClassForType:type] ? class_getName([controller documentClassForType:type]) : "none");
        for (NSDocument *document in controller.documents) {
            NSUInteger windows = 0, visible = 0;
            for (NSWindowController *w in document.windowControllers) { windows += w.window != nil; visible += w.window.isVisible; }
            SAY("opened: a %s of %s, window controllers %lu, windows %lu, visible %lu", object_getClassName(document), document.fileURL.lastPathComponent.UTF8String ?: "no file", (unsigned long)document.windowControllers.count, (unsigned long)windows, (unsigned long)visible);
        }
    });
}

// What the menus say: names, check marks, what is on. A command that only switches a setting is seen here.
static NSUInteger menusSay(void) {
    NSMutableArray *all = [NSMutableArray array];
    list([NSApp mainMenu], @"", @"", all);
    NSArray *items = statusItems();
    for (NSUInteger i = 0; i < items.count; i++) list(statusMenu(items[i]), [NSString stringWithFormat:@"s%lu", i], @"", all);
    NSUInteger sum = 5381;
    for (NSDictionary *d in all) sum = sum * 33 + [[NSString stringWithFormat:@"%@|%@|%@", d[@"name"], d[@"on"], d[@"mark"]] hash];
    return sum & 0xffffffff;
}

// What the application has saved as its settings.
static NSUInteger settingsSay(void) {
    NSString *name = [[NSBundle mainBundle] bundleIdentifier];
    NSDictionary *saved = name ? [[NSUserDefaults standardUserDefaults] persistentDomainForName:name] : nil;
    return [[saved description] hash] & 0xffffffff;
}

static NSDictionary *state(void) {
    NSUndoManager *undo = [[[NSApp keyWindow] firstResponder] undoManager];
    return @{@"windows": @([[NSApp windows] filteredArrayUsingPredicate:[NSPredicate predicateWithFormat:@"visible == YES"]].count), @"undo": @([undo canUndo]), @"undo name": some([undo undoActionName]) ?: @"", @"pasteboard": @([[objc_getClass("NSPasteboard") generalPasteboard] changeCount]),
             @"copied": some([[objc_getClass("NSPasteboard") generalPasteboard] stringForType:@"public.utf8-plain-text"]) ?: @"", @"exceptions": @(exceptions), @"settings": @(settingsSay()), @"menus": @(menusSay()), @"active": @([NSApp isActive]), @"modal": @([NSApp modalWindow] != nil), @"hollow watched": @(entryCount)};
}

static void settle(void) {
    for (NSWindow *w in [[NSApp windows] copy]) {
        if ([w attachedSheet]) [w endSheet:[w attachedSheet] returnCode:NSModalResponseCancel];
        if ([w isMiniaturized]) [w deminiaturize:nil];
        if (([w styleMask] & NSWindowStyleMaskFullScreen) && [atStart containsObject:@([w windowNumber])]) [w toggleFullScreen:nil];
    }
    if ([NSApp modalWindow]) { [NSApp stopModalWithCode:NSModalResponseCancel]; [NSApp abortModal]; }
    for (NSWindow *w in [[NSApp windows] copy])
        if ([w isVisible] && ![atStart containsObject:@([w windowNumber])] && [w level] < NSMainMenuWindowLevel) [w orderOut:nil];
    for (NSWindow *w in [NSApp windows])
        if ([w isVisible] && [atStart containsObject:@([w windowNumber])] && [w canBecomeKeyWindow]) { [w makeKeyAndOrderFront:nil]; break; }
}

static void answer(NSString *number, id what);

// ---- the system log ----
// Where Apple's libraries, and apps, say what went wrong. Nobody sees it unless he looks for it.

extern void _os_log_impl(void *, void *, uint8_t, const char *, uint8_t *, uint32_t);
extern void _os_log_error_impl(void *, void *, uint8_t, const char *, uint8_t *, uint32_t);
extern void _os_log_fault_impl(void *, void *, uint8_t, const char *, uint8_t *, uint32_t);

// The message as the program would have it printed: after two bytes each value has its kind (high half of a byte), its size and its bytes.
static NSString *logText(const char *format, const uint8_t *buf, uint32_t size) {
    NSMutableString *out = [NSMutableString string];
    const uint8_t *at = buf + 2, *end = buf + size;
    for (const char *f = format; *f; f++) {
        if (*f != '%') { [out appendFormat:@"%c", *f]; continue; }
        if (*++f == '%') { [out appendString:@"%"]; continue; }
        if (*f == '{') { while (*f && *f != '}') f++; if (*f) f++; }
        while (*f && !strchr("diouxXcCsSpPfFeEgGaA@m", *f)) f++;
        if (!*f) break;
        if (*f == 'm') { [out appendString:@"(errno)"]; if (at + 2 <= end && !at[1]) at += 2; continue; }
        while (at + 2 <= end && (at[0] >> 4) == 1) at += 2 + at[1];  // a width or a precision
        if (at + 2 > end || at + 2 + at[1] > end) { [out appendString:@"?"]; continue; }
        uint8_t kind = at[0] >> 4, n = at[1];
        union { uint64_t u; int64_t l; double d; void *p; int32_t i; } v = {0};
        memcpy(&v, at + 2, MIN(n, 8));
        at += 2 + n;
        if (kind == 4) [out appendFormat:@"%@", v.p ? [(__bridge id)v.p description] : @"nil"];
        else if (kind == 2) [out appendFormat:@"%s", v.p ? (const char *)v.p : "(null)"];
        else if (strchr("fFeEgGaA", *f)) [out appendFormat:@"%g", v.d];
        else if (strchr("xXp", *f)) [out appendFormat:@"0x%llx", v.u];
        else if (strchr("di", *f)) [out appendFormat:@"%lld", n == 4 ? (long long)v.i : (long long)v.l];
        else if (kind == 0) [out appendFormat:@"%llu", v.u];
        else [out appendString:@"?"];
    }
    return out;
}

static void logged(const char *kind, void *dso, const char *format, uint8_t *buf, uint32_t size) {
    static __thread BOOL inside;
    static const char *told[64];
    static int count;
    if (!folder[0] || inside || !format || count >= 64) return;
    for (int i = 0; i < count; i++) if (told[i] == format) return;
    told[count++] = format;
    inside = YES;
    @autoreleasepool {
        Dl_info info = {0};
        const char *name = dladdr(dso, &info) && info.dli_fname ? strrchr(info.dli_fname, '/') : NULL;
        @try {
            NSString *text = [[logText(format, buf, size) componentsSeparatedByCharactersInSet:[NSCharacterSet newlineCharacterSet]] componentsJoinedByString:@" "];
            SAY("log %s by %s: %s", kind, name ? name + 1 : "?", [text substringToIndex:MIN(text.length, 400)].UTF8String);
        } @catch (NSException *e) { SAY("log %s by %s: %s", kind, name ? name + 1 : "?", format); }
    }
    inside = NO;
}

static void logImpl(void *dso, void *log, uint8_t type, const char *format, uint8_t *buf, uint32_t size) {
    if (type == 0x10 || type == 0x11) logged(type == 0x11 ? "fault" : "error", dso, format, buf, size);
    _os_log_impl(dso, log, type, format, buf, size);
}

static void logErrorImpl(void *dso, void *log, uint8_t type, const char *format, uint8_t *buf, uint32_t size) {
    logged("error", dso, format, buf, size);
    _os_log_error_impl(dso, log, type, format, buf, size);
}

static void logFaultImpl(void *dso, void *log, uint8_t type, const char *format, uint8_t *buf, uint32_t size) {
    logged("fault", dso, format, buf, size);
    _os_log_fault_impl(dso, log, type, format, buf, size);
}

__attribute__((used, section("__DATA,__interpose"))) static struct { const void *mine, *theirs; } interposed[] = {
    {(const void *)logImpl, (const void *)_os_log_impl}, {(const void *)logErrorImpl, (const void *)_os_log_error_impl}, {(const void *)logFaultImpl, (const void *)_os_log_fault_impl}};

// ---- what was asked for by name and isn't there ----
#include "byname.h"

// ---- web views ----
// What is in a web view is another program's work, and the app hears of a script's error only if it listens. So each page gets a listener before its own scripts.

static NSString *const pageListener = @"(function () { if (window.__witness) return; var said = []; Object.defineProperty(window, '__witness', {value: said, enumerable: false});"
    "function say(kind, text) { if (said.length < 30) said.push(kind + ': ' + String(text).slice(0, 300)); }"
    "addEventListener('error', function (e) { var t = e.target; if (e.message) say('error', e.message + ' at ' + e.filename + ':' + e.lineno); else if (t && t !== window) say('not loaded', t.src || t.href || t.tagName); }, true);"
    "addEventListener('unhandledrejection', function (e) { var r = e.reason; say('rejected', r && r.message ? r.message + ' ' + (r.stack || '') : r); });"
    "['error', 'warn'].forEach(function (k) { var was = console[k]; console[k] = function () { say('console.' + k, Array.prototype.slice.call(arguments).join(' ')); return was.apply(console, arguments); }; }); })()";
static NSString *const pageSays = @"JSON.stringify({address: String(location.href).slice(0, 200), state: document.readyState, size: [innerWidth, innerHeight], scripts: document.scripts.length,"
    "elements: document.getElementsByTagName('*').length, text: (document.body ? document.body.innerText : '').slice(0, 1500), said: window.__witness || null})";
static id (*webInitWas)(id, SEL, NSRect, id);

static id webInit(id self, SEL _cmd, NSRect frame, id configuration) {
    @try {
        id script = [objc_getClass("WKUserScript") alloc];
        script = ((id (*)(id, SEL, id, NSInteger, BOOL))objc_msgSend)(script, sel_registerName("initWithSource:injectionTime:forMainFrameOnly:"), pageListener, 0, NO);
        if (script) ((void (*)(id, SEL, id))objc_msgSend)([configuration valueForKey:@"userContentController"], sel_registerName("addUserScript:"), script);
    } @catch (NSException *e) { SAY("no listener in a web view: %s", e.reason.UTF8String); }
    return webInitWas(self, _cmd, frame, configuration);
}

// Every page that the app asks for (some of these call each other: then both are told)
static struct { const char *name; id (*was)(id, SEL, id, id); } webLoads[] = {{"loadRequest:"}, {"loadHTMLString:baseURL:"}, {"loadFileURL:allowingReadAccessToURL:"}, {"loadSimulatedRequest:responseHTMLString:"}, {"loadFileRequest:allowingReadAccessToURL:"}};

static id webLoad(id self, SEL _cmd, id what, id more) {
    for (size_t i = 0; i < sizeof(webLoads) / sizeof(*webLoads); i++) {
        if (strcmp(webLoads[i].name, sel_getName(_cmd))) continue;
        BOOL html = [what isKindOfClass:[NSString class]], two = strchr(webLoads[i].name, ':') != strrchr(webLoads[i].name, ':');
        id result = webLoads[i].was(self, _cmd, what, more);
        SAY("web %s %s%s%s: %s", webLoads[i].name, html ? [NSString stringWithFormat:@"%lu letters", [what length]].UTF8String : [[what description] substringToIndex:MIN([[what description] length], 200)].UTF8String,
            two ? " with " : "", two ? [more description].UTF8String ?: "nothing" : "", result ? "began" : "refused");
        return result;
    }
    return nil;
}

static void watchWeb(void) {
    for (size_t i = 0; i < sizeof(webLoads) / sizeof(*webLoads); i++) {
        Method load = class_getInstanceMethod(objc_getClass("WKWebView"), sel_registerName(webLoads[i].name));
        if (load && !webLoads[i].was) webLoads[i].was = (void *)method_setImplementation(load, (IMP)webLoad);
    }
    Method m = class_getInstanceMethod(objc_getClass("WKWebView"), sel_registerName("initWithFrame:configuration:"));
    if (m && !webInitWas) webInitWas = (void *)method_setImplementation(m, (IMP)webInit);
}

static void webViews(NSView *v, NSMutableArray *out) {
    Class c = objc_getClass("WKWebView");
    if (c && [v isKindOfClass:c]) [out addObject:v];
    else for (NSView *s in v.subviews) webViews(s, out);
}

// The pages answer when they can; one that doesn't within three seconds is told as silent.
static void web(NSString *number) {
    NSMutableArray *views = [NSMutableArray array], *out = [NSMutableArray array];
    for (NSWindow *w in [NSApp windows]) if ([w isVisible]) webViews([w.contentView superview] ?: w.contentView, views);
    __block NSUInteger left = views.count;
    __block BOOL told = NO;
    void (^tell)(void) = [^{ if (!told) { told = YES; answer(number, out); } } copy];
    for (NSView *v in views) {
        NSMutableDictionary *d = [@{@"class": @(object_getClassName(v)), @"at": place([v.window convertRectToScreen:[v convertRect:v.bounds toView:nil]]), @"hidden": @([v isHiddenOrHasHiddenAncestor]), @"silent": @YES} mutableCopy];
        [out addObject:d];
        ((void (*)(id, SEL, id, id))objc_msgSend)(v, sel_registerName("evaluateJavaScript:completionHandler:"), pageSays, ^(id said, NSError *error) {
            [d removeObjectForKey:@"silent"];
            NSDictionary *page = [said isKindOfClass:[NSString class]] ? [NSJSONSerialization JSONObjectWithData:[said dataUsingEncoding:NSUTF8StringEncoding] options:0 error:NULL] : nil;
            if (page) [d addEntriesFromDictionary:page];
            else d[@"trouble"] = error.localizedDescription ?: @"nothing";
            if (--left == 0) tell();
        });
    }
    if (!views.count) tell();
    else dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC), dispatch_get_main_queue(), tell);
}

static void answer(NSString *number, id what) {
    NSString *file = [NSString stringWithFormat:@"%s/%@.json", folder, number], *half = [file stringByAppendingString:@".half"];
    NSData *data = nil;
    @try { data = [NSJSONSerialization dataWithJSONObject:what options:0 error:NULL]; } @catch (NSException *e) { data = [[NSString stringWithFormat:@"{\"trouble\": \"%@\"}", e.name] dataUsingEncoding:NSUTF8StringEncoding]; }
    [data writeToFile:half atomically:NO];
    rename(half.fileSystemRepresentation, file.fileSystemRepresentation);
}

#include "explore.h"

static void serve(NSString *number, NSString *ask) {
    NSRange space = [ask rangeOfString:@" "];
    NSString *word = space.length ? [ask substringToIndex:space.location] : ask, *rest = space.length ? [ask substringFromIndex:NSMaxRange(space)] : @"";
    @try {
        if ([word isEqual:@"tree"]) { watchHollow(); answer(number, tree()); }
        else if ([word isEqual:@"menus"]) { NSMutableArray *out = [NSMutableArray array]; list([NSApp mainMenu], @"", @"", out);
            NSArray *items = statusItems();
            for (NSUInteger i = 0; i < items.count; i++) list(statusMenu(items[i]), [NSString stringWithFormat:@"s%lu", i], @"status item", out);
            answer(number, out); }
        else if ([word isEqual:@"status"]) answer(number, @{@"items": status()});
        else if ([word isEqual:@"state"]) answer(number, state());
        else if ([word isEqual:@"web"]) web(number);
        else if ([word isEqual:@"start"]) { atStart = [NSMutableSet new]; for (NSWindow *w in [NSApp windows]) if ([w isVisible]) [atStart addObject:@([w windowNumber])]; answer(number, @{}); }
        else if ([word isEqual:@"settle"]) { settle(); answer(number, @{}); }
        else if ([word isEqual:@"stay"]) { stayInside(); [outside removeAllObjects]; answer(number, @{}); }  // what the app wants from outside is told, not done
        else if ([word isEqual:@"went"]) { answer(number, @{@"outside": [[outside copy] autorelease] ?: @[]}); [outside removeAllObjects]; }
        else if ([word isEqual:@"free"]) { goOutside(); answer(number, @{}); }
        else if ([word isEqual:@"message"]) { NSAlert *a = alertOpen(); answer(number, a ? alertTold(a) : @{}); }
        else if ([word isEqual:@"reply"]) answer(number, @{@"pressed": @(alertReply(rest))});
        else if ([word isEqual:@"cancel"]) answer(number, @{@"panels": @(cancelPanels())});
        else if ([word isEqual:@"explore"]) { NSString *file = [rest copy]; answer(number, @{}); [NSThread detachNewThreadWithBlock:^{ pthread_setname_np("witness explores"); explore(file); }]; }
        else if ([word isEqual:@"behind"]) { NSString *file = [rest copy]; answer(number, @{}); [NSThread detachNewThreadWithBlock:^{ pthread_setname_np("witness explores"); behind(file); }]; }
        else if ([word isEqual:@"press"] || [word isEqual:@"open"]) {  // these may only return when a panel is closed
            [word isEqual:@"press"] ? press(rest) : openFile(rest);
            answer(number, @{});
        } else answer(number, @{@"trouble": @"unknown"});
    } @catch (NSException *e) {
        SAY("exception from \"%s\": %s: %s", ask.UTF8String, e.name.UTF8String, e.reason.UTF8String);
        SAY("thrown by %s", thrower(e).UTF8String);
        exceptions++;
        answer(number, @{@"exception": [NSString stringWithFormat:@"%@: %@", e.name, e.reason]});
    }
}

static void onFirstThread(void (^what)(void)) {
    NSArray *modes = @[(id)kCFRunLoopCommonModes, @"NSModalPanelRunLoopMode", @"NSEventTrackingRunLoopMode"];
    CFRunLoopPerformBlock(CFRunLoopGetMain(), (CFTypeRef)modes, what);
    CFRunLoopWakeUp(CFRunLoopGetMain());
}

static void *hear(void *nothing) {
    pthread_setname_np("witness");
    int next = 1;
    __block volatile double answered = CFAbsoluteTimeGetCurrent();
    double asked = 0;
    BOOL waiting = NO;
    int told = 0;
    double toldAt = 0;
    for (;;) {
        @autoreleasepool {
            char path[1100], text[1100] = {0};
            snprintf(path, sizeof(path), "%s/%d.ask", folder, next);
            FILE *f = fopen(path, "r");
            if (f) {
                fread(text, 1, sizeof(text) - 1, f); fclose(f);
                NSString *number = [@(next) stringValue], *ask = [@(text) stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
                next++;
                SAY("step %s", ask.UTF8String);
                onFirstThread([^{ serve(number, ask); } copy]);
            }
            double now = CFAbsoluteTimeGetCurrent();
            if (waiting && answered >= asked) {
                if (answered - asked > 1.5) SAY("stall %d ms", (int)((answered - asked) * 1000));
                waiting = NO;
            }
            if (waiting && now - asked > 4 && told < 2 && now - toldAt > 4) { told++; toldAt = now; pthread_kill(first, SIGINFO); }  // twice: what is the same both times is where it hangs
            if (!waiting) told = 0;
            if (!waiting && NSApp && now - asked > 0.5) { asked = now; waiting = YES; onFirstThread([^{ answered = CFAbsoluteTimeGetCurrent(); } copy]); }
        }
        usleep(40000);
    }
    return NULL;
}

@interface Witness : NSObject @end
@implementation Witness
- (void)witnessReportException:(NSException *)e {  // NSApplication's, where an exception ends that nobody caught
    exceptions++;
    SAY("exception %s: %s", e.name.UTF8String, e.reason.UTF8String);
    SAY("thrown by %s", thrower(e).UTF8String);
    [self witnessReportException:e];
}
+ (void)ready:(NSNotification *)n {
    Method was = class_getInstanceMethod(objc_getClass("NSApplication"), @selector(reportException:)), mine = class_getInstanceMethod(self, @selector(witnessReportException:));
    static BOOL once;
    if (once || !was) return;
    once = YES;
    class_addMethod(objc_getClass("NSApplication"), @selector(witnessReportException:), method_getImplementation(mine), method_getTypeEncoding(mine));
    method_exchangeImplementations(was, class_getInstanceMethod(objc_getClass("NSApplication"), @selector(witnessReportException:)));
    watchHollow();
    SAY("ready, %zu hollow methods watched", entryCount);
}
@end

#include "leave.h"
__attribute__((constructor)) static void begin(int count, char **arguments, char **environment) {
    const char *where = getenv("WITNESS");
    if (!where || strlen(where) >= sizeof(folder)) return;
    strcpy(folder, where);
    if (!objc_getClass("NSApplication")) return;  // a small program that starts the real one: the witness goes along into that
    leaveNoGap(environment, (const char *const[]){"DYLD_INSERT_LIBRARIES", "WITNESS", NULL});  // not into the programs that it starts
    askedOff = getenv("WITNESS_NAMES") && !strcmp(getenv("WITNESS_NAMES"), "0");
    strictStart();
    watchFaults();
    watchStatusItems();
    watchAlerts();
    watchResources();
    if (!getenv("WITNESS_ERRORS") || strcmp(getenv("WITNESS_ERRORS"), "0")) watchErrors();
    if (getenv("WITNESS_FREED")) watchFreed();
    watchWeb();
    [[NSNotificationCenter defaultCenter] addObserver:[Witness class] selector:@selector(ready:) name:@"NSApplicationWillFinishLaunchingNotification" object:nil];
    first = pthread_self();
    pthread_t t;
    pthread_create(&t, NULL, hear, NULL);
}

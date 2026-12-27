// swap.m: other behaviour for single methods of Darling in a running app, without building anything: an experiment that separates "this is wrong" from "this is why".
// SWAP names a file with one line for each: WHAT <tab> -[Class selector]
//   nothing   does nothing and gives back 0, nil, NO or a structure of zeros, whatever it did before
//   self      gives back the receiver
//   inherit   as if the class didn't have it: what its parent does
//   watch     changes nothing and counts the calls (64 methods at most). The explorer names every function of the app before it tries it (seam_part, as for the border recorder); at the next name, and every
//             0.3 seconds, "SWAP ran N -[Class selector] in FUNCTION" is said. So the judge of a repair knows which functions run through what was changed. Not together with SEAM.
//   log       changes nothing and says each call: who, with what, from where, and what came back (32 methods at most; 40 calls of each in one function of the app). For whoever looks for a cause and can't run the app
//             themselves (factory-next/reconstruction/loop/turn.py). "SWAP log -[C sel] in FUNCTION: <C 0x1>, argument, ... | called by LIBRARY symbol", then "SWAP back -[C sel]: value"; without a "back" it raised.
//   add       only if the class has no such method: gives it one that does nothing and gives back 0 or nil. The app gets past the place; what the method was to do is missing
//   one       gives back 1 or YES
//   bury      with -[NSObject dealloc]: nothing is freed any more. An object that ends becomes a gravestone; whoever still sends it something gets nothing back, and it is written down once for each class and message:
//             "DEAD Class got message | freed: places | used: places". An app that dies of a freed object lives on and says which one it was
// Says "SWAP ..." for each when it is in place, and again when it is used for the first time.
// Used by farm.py (SWAP=FILE). Loaded with DYLD_INSERT_LIBRARIES; made by cloud/probe.sh swap.
#import <Foundation/Foundation.h>
#include <mach-o/dyld.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <execinfo.h>
#include <pthread.h>
#include <unistd.h>
#include <stdatomic.h>

#define MOST 512
static struct swap { char what[12], cls[160], sel[256]; char sign; BOOL done; } swaps[MOST];
static int count;

#if defined(__x86_64__)
__attribute__((naked)) static void nothing(void) { __asm__("xorl %eax, %eax\n xorl %edx, %edx\n xorps %xmm0, %xmm0\n xorps %xmm1, %xmm1\n fldz\n fstp %st(0)\n ret"); }
__attribute__((naked)) static void own(void) { __asm__("movq %rdi, %rax\n ret"); }
#else
__attribute__((naked)) static void nothing(void) { __asm__("mov x0, #0\n mov x1, #0\n movi d0, #0\n movi d1, #0\n movi d2, #0\n movi d3, #0\n ret"); }
__attribute__((naked)) static void own(void) { __asm__("ret"); }
#endif
#define ZEROS(n) typedef struct { long v[n]; } zeros##n; static zeros##n give##n(id self, SEL _cmd) { zeros##n z = {{0}}; return z; }
ZEROS(3) ZEROS(4) ZEROS(5) ZEROS(6) ZEROS(8) ZEROS(16)

// One way through for each watched method: it counts and jumps on to the method itself. No register is touched, so any arguments and any answer go through, and the method sees its own caller.
#define WATCHED 64
__attribute__((used)) long watch_ran[WATCHED]; __attribute__((used)) IMP watch_real[WATCHED];
static long watch_told[WATCHED]; static struct swap *watch_who[WATCHED]; static int watching; static char part[600] = "start"; static pthread_mutex_t telling = PTHREAD_MUTEX_INITIALIZER;
#if defined(__x86_64__)
__asm__(".text\n.p2align 4\n_watch_ways:\n.set watch_i, 0\n.rept 64\n.p2align 5\n lock incq _watch_ran+8*watch_i(%rip)\n jmpq *_watch_real+8*watch_i(%rip)\n.set watch_i, watch_i+1\n.endr\n");
extern char watch_ways[];
static IMP way(int i) { return (IMP) (watch_ways + 32 * i); }
#else
static IMP way(int i) { return NULL; }  // ARM: not written; "can't" is said, and the judge then says "not known"
#endif

// One way through for each logged method. It has a frame that the unwinder knows, so an exception goes through it; the first 16 words of arguments on the stack are handed on, which is all that Cocoa's methods have.
#define LOGGED 32
__attribute__((used)) IMP log_real[LOGGED]; static struct swap *log_who[LOGGED]; static char *log_types[LOGGED]; static int logging; static _Atomic int log_said[LOGGED];
#if defined(__x86_64__)
__attribute__((used)) void log_note(long i, const long *g, const double *x, const long *stack, void *from); __attribute__((used)) void log_back(long i, const long *g, const double *x);
__asm__(".text\n.p2align 4\n_log_ways:\n.set log_i, 0\n.rept 32\n.p2align 4\n.cfi_startproc\n pushq $log_i\n .cfi_def_cfa_offset 16\n jmp _log_way\n.cfi_endproc\n.set log_i, log_i+1\n.endr\n"
        ".p2align 4\n_log_way:\n.cfi_startproc\n .cfi_def_cfa_offset 16\n pushq %rbp\n .cfi_def_cfa_offset 24\n .cfi_offset %rbp, -24\n movq %rsp, %rbp\n .cfi_def_cfa_register %rbp\n subq $216, %rsp\n"
        " movq %rdi, -56(%rbp)\n movq %rsi, -48(%rbp)\n movq %rdx, -40(%rbp)\n movq %rcx, -32(%rbp)\n movq %r8, -24(%rbp)\n movq %r9, -16(%rbp)\n movq %rax, -8(%rbp)\n"
        " movups %xmm0, -184(%rbp)\n movups %xmm1, -168(%rbp)\n movups %xmm2, -152(%rbp)\n movups %xmm3, -136(%rbp)\n movups %xmm4, -120(%rbp)\n movups %xmm5, -104(%rbp)\n movups %xmm6, -88(%rbp)\n movups %xmm7, -72(%rbp)\n"
        " movq 8(%rbp), %rdi\n leaq -56(%rbp), %rsi\n leaq -184(%rbp), %rdx\n leaq 24(%rbp), %rcx\n movq 16(%rbp), %r8\n callq _log_note\n"
        " subq $128, %rsp\n xorl %ecx, %ecx\n1: movq 24(%rbp,%rcx,8), %rax\n movq %rax, (%rsp,%rcx,8)\n incq %rcx\n cmpq $16, %rcx\n jne 1b\n"
        " movups -184(%rbp), %xmm0\n movups -168(%rbp), %xmm1\n movups -152(%rbp), %xmm2\n movups -136(%rbp), %xmm3\n movups -120(%rbp), %xmm4\n movups -104(%rbp), %xmm5\n movups -88(%rbp), %xmm6\n movups -72(%rbp), %xmm7\n"
        " movq 8(%rbp), %r11\n leaq _log_real(%rip), %r10\n movq (%r10,%r11,8), %r11\n movq -56(%rbp), %rdi\n movq -48(%rbp), %rsi\n movq -40(%rbp), %rdx\n movq -32(%rbp), %rcx\n movq -24(%rbp), %r8\n movq -16(%rbp), %r9\n movq -8(%rbp), %rax\n callq *%r11\n"
        " movq %rax, -56(%rbp)\n movq %rdx, -48(%rbp)\n movups %xmm0, -184(%rbp)\n movups %xmm1, -168(%rbp)\n movq 8(%rbp), %rdi\n leaq -56(%rbp), %rsi\n leaq -184(%rbp), %rdx\n callq _log_back\n"
        " movq -56(%rbp), %rax\n movq -48(%rbp), %rdx\n movups -184(%rbp), %xmm0\n movups -168(%rbp), %xmm1\n leave\n .cfi_def_cfa %rsp, 16\n addq $8, %rsp\n .cfi_def_cfa_offset 8\n ret\n.cfi_endproc\n");
extern char log_ways[];
static IMP log_way(int i) { return (IMP) (log_ways + 16 * i); }

static void places(void *const *at, int n, char *to, size_t room);
static __thread int log_deep, log_busy;
static const char *plain_type(const char *t) { while (*t && strchr("rnNoORVA", *t)) t++; return t; }
static size_t say_value(char *to, size_t room, const char *t, long g, double x) {
    switch (*t) {
        case 'v': return (size_t) snprintf(to, room, "nothing");
        case '@': {
            id o = (id) g;
            if (o == nil) return (size_t) snprintf(to, room, "nil");
            Class c = object_getClass(o);
            BOOL block = t[1] == '?', tells = NO;
            if (!block) for (Class a = c; a != Nil && !tells; a = class_getSuperclass(a)) { const char *n = class_getName(a); tells = !strcmp(n, "NSString") || !strcmp(n, "NSNumber") || !strcmp(n, "NSIndexSet") || !strcmp(n, "NSURL") || !strcmp(n, "NSArray") || !strcmp(n, "NSDictionary") || !strcmp(n, "NSNotification") || !strcmp(n, "NSError") || !strcmp(n, "NSException") || !strcmp(n, "NSIndexPath"); }
            if (block) return (size_t) snprintf(to, room, "a block");
            if (!tells) return (size_t) snprintf(to, room, "<%s 0x%lx>", class_getName(c), g);
            @autoreleasepool {
                char text[200] = "?";
                @try { NSString *d = [o isKindOfClass: [NSNotification class]] ? [(NSNotification *) o name] : [o description]; if ([d length] > 150) d = [d substringToIndex: 150]; snprintf(text, sizeof text, "%s", [d UTF8String] ?: "?"); } @catch (id e) { }
                for (char *p = text; *p; p++) if (*p == '\n') *p = ' ';
                return (size_t) snprintf(to, room, "%s '%s'", class_isMetaClass(c) ? "class" : class_getName(c), text);
            }
        }
        case '#': return (size_t) snprintf(to, room, "class %s", g ? class_getName((Class) g) : "Nil");
        case ':': return (size_t) snprintf(to, room, "@selector(%s)", g ? sel_getName((SEL) g) : "none");
        case 'c': case 'B': case 'C': return (size_t) snprintf(to, room, "%d", (int) (signed char) g);
        case 'i': case 's': return (size_t) snprintf(to, room, "%d", (int) g);
        case 'I': case 'S': return (size_t) snprintf(to, room, "%u", (unsigned) g);
        case 'q': case 'l': return g == NSIntegerMax ? (size_t) snprintf(to, room, "NSNotFound") : (size_t) snprintf(to, room, "%ld", g);
        case 'Q': case 'L': return g == NSIntegerMax ? (size_t) snprintf(to, room, "NSNotFound") : (size_t) snprintf(to, room, "%lu", (unsigned long) g);
        case 'd': return (size_t) snprintf(to, room, "%g", x);
        case 'D': return (size_t) snprintf(to, room, "a long double");
        case 'f': { float f; memcpy(&f, &x, 4); return (size_t) snprintf(to, room, "%g", f); }
        default: return (size_t) snprintf(to, room, g ? "at 0x%lx" : "NULL", g);
    }
}
static BOOL in_memory(const char *t) { NSUInteger size = 0; if (*t != '{' && *t != '(') return NO; NSGetSizeAndAlignment(t, &size, NULL); return size > 16; }

void log_note(long i, const long *g, const double *x, const long *stack, void *from) {
    int deep = log_deep++;
    if (log_busy || atomic_fetch_add(&log_said[i], 1) >= 40) return;
    log_busy = 1;
    char line[1800], where[400]; size_t used = 0; const char *t = plain_type(log_types[i]);
    int ng = in_memory(t) ? 1 : 0, nx = 0, ns = 0, n = 0;
    for (t = NSGetSizeAndAlignment(t, NULL, NULL); *t && used + 300 < sizeof line; n++) {
        while (*t >= '0' && *t <= '9') t++;
        if (*t == 0) break;
        const char *p = plain_type(t); NSUInteger size = 0; NSGetSizeAndAlignment(p, &size, NULL);
        #define WORD (ng < 6 ? g[ng++] : ns < 16 ? stack[ns++] : 0)
        #define REAL (nx < 8 ? x[2 * nx++] : ns < 16 ? *(const double *) &stack[ns++] : 0)
        if (n != 1) used += (size_t) snprintf(line + used, sizeof line - used, "%s", n ? ", " : "");
        if (*p == '{' && size > 16) {
            const double *d = (const double *) (stack + ns); ns += (int) (size + 7) / 8;
            used += (size_t) snprintf(line + used, sizeof line - used, strstr(p, "Rect=") && ns <= 16 ? "{%g %g %g %g}" : "a structure", d[0], d[1], d[2], d[3]);
        } else if (!strncmp(p, "{_NSRange", 9)) { unsigned long a = (unsigned long) WORD, b = (unsigned long) WORD; used += (size_t) snprintf(line + used, sizeof line - used, a == NSIntegerMax ? "{NSNotFound, %2$lu}" : "{%1$lu, %2$lu}", a, b);
        } else if (!strncmp(p, "{CGPoint", 8) || !strncmp(p, "{CGSize", 7)) { double a = REAL, b = REAL; used += (size_t) snprintf(line + used, sizeof line - used, "{%g, %g}", a, b);
        } else if (*p == '{' || *p == '(') { used += (size_t) snprintf(line + used, sizeof line - used, "... (a small structure, not read)"); break;
        } else if (*p == 'd' || *p == 'f') used += say_value(line + used, sizeof line - used, p, 0, REAL);
        else { long v = WORD; if (n == 0) used += (size_t) snprintf(line + used, sizeof line - used, "<%s 0x%lx>", v ? object_getClassName((id) v) : "nil", v); else if (n > 1) used += say_value(line + used, sizeof line - used, p, v, 0); }
        t = NSGetSizeAndAlignment(p, NULL, NULL);
        if (t == NULL) break;
    }
    line[used < sizeof line ? used : sizeof line - 1] = 0;
    void *at[1] = {from}; places(at, 1, where, sizeof where);
    fprintf(stderr, "SWAP log %*s%c[%s %s] in %s: %s | called by %s\n", deep < 12 ? 2 * deep : 24, "", log_who[i]->sign, log_who[i]->cls, log_who[i]->sel, part, line, where);
    log_busy = 0;
}

void log_back(long i, const long *g, const double *x) {
    int deep = log_deep > 0 ? --log_deep : 0;
    if (log_busy || atomic_load(&log_said[i]) > 40) return;
    log_busy = 1;
    char line[600]; const char *t = plain_type(log_types[i]);
    if (in_memory(t)) { const double *d = (const double *) g[0]; snprintf(line, sizeof line, strstr(t, "Rect=") ? "{%g %g %g %g}" : "a structure", d[0], d[1], d[2], d[3]); }
    else if (!strncmp(t, "{_NSRange", 9)) snprintf(line, sizeof line, g[0] == NSIntegerMax ? "{NSNotFound, %2$lu}" : "{%1$lu, %2$lu}", g[0], g[1]);
    else if (!strncmp(t, "{CGPoint", 8) || !strncmp(t, "{CGSize", 7)) snprintf(line, sizeof line, "{%g, %g}", x[0], x[2]);
    else if (*t == '{' || *t == '(') snprintf(line, sizeof line, "a small structure");
    else say_value(line, sizeof line, t, g[0], x[0]);
    fprintf(stderr, "SWAP back %*s%c[%s %s]: %s\n", deep < 12 ? 2 * deep : 24, "", log_who[i]->sign, log_who[i]->cls, log_who[i]->sel, line);
    log_busy = 0;
}
#else
static IMP log_way(int i) { return NULL; }
#endif

static void tell(void) {  // what ran since the last time belongs to the function that was named last
    pthread_mutex_lock(&telling);
    for (int i = 0; i < watching; i++) {
        long now = watch_ran[i];
        if (now != watch_told[i])
            fprintf(stderr, "SWAP ran %ld %c[%s %s] in %s\n", now - watch_told[i], watch_who[i]->sign, watch_who[i]->cls, watch_who[i]->sel, part);
        watch_told[i] = now;
    }
    pthread_mutex_unlock(&telling);
}

__attribute__((visibility("default"))) void seam_part(const char *name) {
    tell();
    pthread_mutex_lock(&telling);
    snprintf(part, sizeof(part), "%s", name != NULL ? name : "?");
    for (char *c = part; *c; c++)
        if (*c == '\n')
            *c = ' ';
    for (int i = 0; i < logging; i++)
        atomic_store(&log_said[i], 0);
    pthread_mutex_unlock(&telling);
}

static void *teller(void *unused) {  // an app that ends in the middle of a function has still said what ran
    for (;;) {
        usleep(300000);
        tell();
    }
    return NULL;
}

static IMP empty(const char *types) {
    NSUInteger size = 0;
    if (*types == '{' || *types == '(')
        NSGetSizeAndAlignment(types, &size, NULL);
    switch (size <= 16 ? 0 : (size + 7) / 8) {
        case 0: return (IMP) nothing;
        case 3: return (IMP) give3;
        case 4: return (IMP) give4;
        case 5: return (IMP) give5;
        case 6: return (IMP) give6;
        case 7: case 8: return (IMP) give8;
        default: return size <= 128 ? (IMP) give16 : NULL;
    }
}

__attribute__((unused)) static long one(void) { return 1; }

static const char *missing(SEL sel) {
    size_t colons = 0;
    for (const char *c = sel_getName(sel); *c; c++)
        colons += *c == ':';
    return colons == 0 ? "@@:" : colons == 1 ? "@@:@" : colons == 2 ? "@@:@@" : colons == 3 ? "@@:@@@" : "@@:@@@@";
}

// ---- gravestones ----
#define GRAVES (1 << 17)
#define DEEP 14
static struct grave { _Atomic(uintptr_t) who; Class was; void *by[DEEP]; } *graves;
static Class gravestone;

static void places(void *const *at, int n, char *to, size_t room) {
    size_t used = 0;
    to[0] = 0;
    for (int i = 0; i < n && used + 220 < room; i++) {
        Dl_info d;
        if (at[i] == NULL || !dladdr(at[i], &d) || d.dli_fname == NULL)
            continue;
        const char *image = strrchr(d.dli_fname, '/');
        image = image ? image + 1 : d.dli_fname;
        if (!strcmp(image, "swap.dylib") || !strcmp(image, "libobjc.A.dylib"))
            continue;
        used += (size_t) snprintf(to + used, room - used, "%s%s  %.120s+0x%lx", used ? " < " : "", image, d.dli_sname && strcmp(d.dli_sname, "_mh_execute_header") ? d.dli_sname : "", (unsigned long) ((char *) at[i] - (char *) (d.dli_sname && strcmp(d.dli_sname, "_mh_execute_header") ? d.dli_saddr : d.dli_fbase)));
    }
}

static void bury(id self, SEL _cmd) {
    Class was = object_getClass(self);
    objc_destructInstance(self);  // all but the memory: what points to it weakly gets nil, as it should
    uintptr_t p = (uintptr_t) self;
    for (size_t i = (p >> 4) * 0x9E3779B97F4A7C15ull >> 47, n = 0; n < 64; i = (i + 1) & (GRAVES - 1), n++) {
        uintptr_t none = 0;
        if (atomic_compare_exchange_strong(&graves[i].who, &none, p)) {
            graves[i].was = was;
            void *at[DEEP + 2];
            int got = backtrace(at, DEEP + 2);
            for (int k = 2; k < got; k++)
                graves[i].by[k - 2] = at[k];
            break;
        }
    }
    object_setClass(self, gravestone);
}

static struct grave *grave_of(id o) {
    uintptr_t p = (uintptr_t) o;
    for (size_t i = (p >> 4) * 0x9E3779B97F4A7C15ull >> 47, n = 0; n < 64; i = (i + 1) & (GRAVES - 1), n++)
        if (atomic_load(&graves[i].who) == p)
            return &graves[i];
    return NULL;
}

static void told(id o, SEL sel) {
    struct grave *known = grave_of(o);
    if (known == NULL)
        return;  // the runtime's own questions to the class
    static _Atomic(uintptr_t) said[512];
    struct grave *g = known;
    uintptr_t key = (uintptr_t) (g ? g->was : Nil) ^ ((uintptr_t) sel << 1);
    for (size_t i = key * 0x9E3779B97F4A7C15ull >> 55, n = 0; n < 512; i = (i + 1) & 511, n++) {
        uintptr_t there = 0;
        if (atomic_compare_exchange_strong(&said[i], &there, key))
            break;
        if (there == key)
            return;
    }
    char freed[2600], used[2600];
    void *at[DEEP + 3];
    int got = backtrace(at, DEEP + 3);
    places(g ? g->by : NULL, g ? DEEP : 0, freed, sizeof freed);
    places(at + 2, got > 2 ? got - 2 : 0, used, sizeof used);
    fprintf(stderr, "DEAD %s got %s | freed: %s | used: %s\n", g ? class_getName(g->was) : "?", sel_getName(sel), freed, used);
}

static id still(id self, SEL _cmd) { told(self, _cmd); return self; }
static long silent(id self, SEL _cmd) { told(self, _cmd); return 0; }
static BOOL resolve(id cls, SEL _cmd, SEL sel) {
    const char *n = sel_getName(sel);
    BOOL own = !strcmp(n, "retain") || !strcmp(n, "autorelease") || !strcmp(n, "self");
    class_addMethod(gravestone, sel, own ? (IMP) still : (IMP) silent, own ? "@@:" : "q@:");
    return YES;
}

static void dig(void) {
    graves = calloc(GRAVES, sizeof *graves);
    gravestone = objc_allocateClassPair(Nil, "Gravestone", 0);
    class_addMethod(object_getClass(gravestone), @selector(resolveInstanceMethod:), (IMP) resolve, "c@::");
    class_addMethod(gravestone, @selector(retain), (IMP) still, "@@:");
    class_addMethod(gravestone, @selector(autorelease), (IMP) still, "@@:");
    class_addMethod(gravestone, @selector(release), (IMP) silent, "v@:");
    objc_registerClassPair(gravestone);
}

static void lay(void) {
    for (int i = 0; i < count; i++) {
        struct swap *s = &swaps[i];
        if (s->done)
            continue;
        Class cls = objc_getClass(s->cls);
        if (cls == Nil)
            continue;
        if (s->sign == '+')
            cls = object_getClass(cls);
        SEL sel = sel_registerName(s->sel);
        Method method = class_getInstanceMethod(cls, sel);
        if (!strcmp(s->what, "bury")) {
            s->done = YES;
            dig();
            class_replaceMethod(cls, sel, (IMP) bury, "v@:");
            fprintf(stderr, "SWAP laid: bury %c[%s %s]\n", s->sign, s->cls, s->sel);
            continue;
        }
        if (!strcmp(s->what, "add")) {
            s->done = YES;
            if (method == NULL) {
                class_addMethod(cls, sel, (IMP) nothing, missing(sel));
                fprintf(stderr, "SWAP laid: add %c[%s %s]\n", s->sign, s->cls, s->sel);
            }
            continue;
        }
        if (method == NULL)
            continue;
        const char *types = method_getTypeEncoding(method);
        IMP imp = !strcmp(s->what, "nothing") ? empty(types) : !strcmp(s->what, "self") ? (IMP) own : !strcmp(s->what, "one") ? (IMP) one : !strcmp(s->what, "inherit") ? class_getMethodImplementation(class_getSuperclass(cls), sel) : NULL;
        if (!strcmp(s->what, "watch") && watching < WATCHED && way(0) != NULL) {
            watch_real[watching] = class_getMethodImplementation(cls, sel);
            watch_who[watching] = s;
            imp = way(watching++);
            if (watching == 1) {
                pthread_t t;
                pthread_create(&t, NULL, teller, NULL);
            }
        }
        if (!strcmp(s->what, "log") && logging < LOGGED && log_way(0) != NULL) {
            log_real[logging] = class_getMethodImplementation(cls, sel);
            log_who[logging] = s;
            log_types[logging] = strdup(types);
            imp = log_way(logging++);
        }
        s->done = YES;
        if (imp == NULL) {
            fprintf(stderr, "SWAP can't: %s %c[%s %s]\n", s->what, s->sign, s->cls, s->sel);
            continue;
        }
        class_replaceMethod(cls, sel, imp, types);
        fprintf(stderr, "SWAP laid: %s %c[%s %s]\n", s->what, s->sign, s->cls, s->sel);
    }
}

static void added(const struct mach_header *header, intptr_t slide) {
    lay();
}

// Rust, Swift and others make classes while the app runs
static void registered(Class cls) {
    objc_registerClassPair(cls);
    lay();
}
__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *new, *old; } instead = {(const void *) registered, (const void *) objc_registerClassPair};

__attribute__((constructor)) static void begin(void) {
    const char *path = getenv("SWAP");
    FILE *f = path != NULL ? fopen(path, "r") : NULL;
    if (f == NULL)
        return;
    char line[600];
    while (count < MOST && fgets(line, sizeof(line), f) != NULL) {
        struct swap *s = &swaps[count];
        if (sscanf(line, "%11s %c[%159s %255[^]]]", s->what, &s->sign, s->cls, s->sel) == 4)
            count++;
    }
    fclose(f);
    lay();
    _dyld_register_func_for_add_image(added);
}

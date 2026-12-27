// The Objective-C runtime under many threads: weak references against dealloc, @synchronized, associated objects, classes that come
// and go, methods that are exchanged while others call them, exceptions, autorelease pools, dlopen and dlclose meanwhile. Method caches
// that grow leave the old ones as garbage; the runtime frees it only when no thread reads a cache (objc-cache.mm, _collecting_in_critical).
#import <Foundation/Foundation.h>
#include "watch.h"
#include <dlfcn.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <signal.h>
extern id objc_loadWeakRetained(id *); extern id objc_storeWeak(id *, id);
static double until; static atomic_ulong born, gone, weak_hits, weak_nil, synced, assoc, assoc_gone, classes, calls, swaps, thrown, caught, finally_, pooled, pool_gone, opened;
#define MARK 0x600DF00D600DF00Dull
#define TURN(name) int s = sit(name); unsigned r = 41 * ((unsigned)(uintptr_t)num + 3); while (seconds() < until)
#define PULSE atomic_fetch_add(&seat[s].pulse, 1)
@interface Thing : NSObject { @public uint64_t mark; atomic_ulong *count; } - (int)one; - (int)two; - (uint64_t)markNow; @end
@implementation Thing
- (int)one { return 1; } - (int)two { return 2; } - (uint64_t)markNow { return mark; }
- (void)dealloc { if (mark != MARK) WRONG("dealloc", "mark 0x%llx", mark); mark = 0xDEAD; if (count) atomic_fetch_add(count, 1); [super dealloc]; }
@end
static Thing *thing(atomic_ulong *made, atomic_ulong *ended) { Thing *t = [Thing new]; t->mark = MARK; t->count = ended; if (made) atomic_fetch_add(made, 1); return t; }
static id slots[16]; static pthread_mutex_t slot_lock[16];
static void *owners(void *num) { TURN("weak: owner") { int i = (int)(rnd(&r) % 16); Thing *t = thing(&born, &gone); objc_storeWeak(&slots[i], t); if (rnd(&r) & 1) for (volatile int k = rnd(&r) % 3000; k > 0; k--); [t release]; PULSE; } rise(s); return NULL; }
static void *lookers(void *num) { TURN("weak: looker") { Thing *t = objc_loadWeakRetained(&slots[rnd(&r) % 16]); if (t) { if (t->mark != MARK || [t markNow] != MARK) WRONG("weak-reference", "to a dead object, mark 0x%llx", t->mark); weak_hits++; [t release]; } else weak_nil++; PULSE; } rise(s); return NULL; }
static NSObject *locks[3]; static unsigned long plain[3]; static atomic_ulong exact[3];
static void *syncers(void *num) { TURN("@synchronized") { int i = (int)(rnd(&r) % 3); @synchronized (locks[i]) { @synchronized (locks[i]) { plain[i]++; } exact[i]++; } synced++; NSObject *own = [NSObject new]; @synchronized (own) { r++; } [own release]; PULSE; } rise(s); return NULL; }
static NSObject *holders[4];
static void *associates(void *num) { static char key[8]; TURN("associated objects") { NSObject *h = rnd(&r) & 1 ? holders[rnd(&r) % 4] : [NSObject new]; int own = h != holders[0] && h != holders[1] && h != holders[2] && h != holders[3]; for (int i = 0; i < 4; i++) { Thing *t = thing(&assoc, &assoc_gone); objc_setAssociatedObject(h, &key[rnd(&r) % 8], t, OBJC_ASSOCIATION_RETAIN); [t release]; @autoreleasepool { Thing *g = objc_getAssociatedObject(h, &key[rnd(&r) % 8]); if (g && g->mark != MARK) WRONG("associated-object", "mark 0x%llx", g->mark); } } if (own) [h release]; PULSE; } rise(s); return NULL; }
#define SELS 600
static SEL sels[SELS]; static IMP imps[SELS];
static void *makers(void *num) { // a class of its own, its cache grown step by step, then thrown away
    TURN("classes that come and go") { char n[60]; snprintf(n, sizeof n, "Made_%d_%u_%lu", (int)(uintptr_t)num, r, classes++); Class c = objc_allocateClassPair([NSObject class], n, 0); if (!c) { WRONG("allocateClassPair", "%s", n); continue; } int k = (int)(rnd(&r) % (SELS - 10)) + 10; for (int i = 0; i < k; i++) if (!class_addMethod(c, sels[i], imps[i], "i@:")) WRONG("addMethod", "%d", i); objc_registerClassPair(c); id o = [c new]; for (int i = 0; i < k; i++) { int g = ((int (*)(id, SEL))objc_msgSend)(o, sels[i]); if (g != i) WRONG("method-of-a-new-class", "%d for %d", g, i); if (i && i % 7 == 0) { g = ((int (*)(id, SEL))objc_msgSend)(o, sels[i / 2]); if (g != i / 2) WRONG("cached-method", "%d for %d", g, i / 2); } calls++; } if (NSClassFromString([NSString stringWithUTF8String:n]) != c) WRONG("class-by-name", "%s", n); [o release]; objc_disposeClassPair(c); PULSE; } rise(s); return NULL; }
static Class shared; static id shared_one;
static void *callers(void *num) { TURN("calls while methods are exchanged") { for (int k = 0; k < 400; k++) { int i = (int)(rnd(&r) % SELS), g = ((int (*)(id, SEL))objc_msgSend)(shared_one, sels[i]); if (g != i && g != (i ^ 1)) WRONG("exchanged-method", "%d for %d", g, i); } calls += 400; PULSE; } rise(s); return NULL; }
static void *swappers(void *num) { TURN("exchange methods") { int i = (int)(rnd(&r) % SELS) & ~1; method_exchangeImplementations(class_getInstanceMethod(shared, sels[i]), class_getInstanceMethod(shared, sels[i ^ 1])); swaps++; if (rnd(&r) % 4 == 0) usleep(rnd(&r) % 400); PULSE; } rise(s); return NULL; }
__attribute__((noinline)) static void throws(int depth, unsigned key) { @autoreleasepool { [[[NSObject alloc] init] autorelease]; if (depth) { @try { throws(depth - 1, key); } @finally { finally_++; } } else { thrown++; if (key & 1) @throw [NSException exceptionWithName:@"Storm" reason:[NSString stringWithFormat:@"%u", key] userInfo:nil]; [NSException raise:NSInvalidArgumentException format:@"%u", key]; } } }
static void *throwers(void *num) { TURN("exceptions") { unsigned key = rnd(&r); @autoreleasepool { @try { throws(5, key); WRONG("exception", "not thrown"); } @catch (NSException *e) { if ((unsigned)strtoul(e.reason.UTF8String, NULL, 10) != key) WRONG("exception-reason", "%s for %u", e.reason.UTF8String, key); caught++; } } PULSE; } rise(s); return NULL; }
static void *poolers(void *num) { TURN("autorelease pools") { @autoreleasepool { int n = (int)(rnd(&r) % 700); for (int i = 0; i < n; i++) { [thing(&pooled, &pool_gone) autorelease]; if (i % 97 == 0) @autoreleasepool { [thing(&pooled, &pool_gone) autorelease]; } } NSMutableArray *a = [NSMutableArray array]; for (int i = 0; i < 20; i++) [a addObject:[NSString stringWithFormat:@"%d", i]]; if (![[a componentsJoinedByString:@","] hasSuffix:@"18,19"]) WRONG("array-in-a-pool", "wrong"); } PULSE; } rise(s); return NULL; }
static void *loaders(void *num) { static const char *const l[] = {"/usr/lib/libxml2.2.dylib", "/usr/lib/libsqlite3.dylib", "/usr/lib/libcups.2.dylib", "/System/Library/Frameworks/ExceptionHandling.framework/ExceptionHandling", "/usr/lib/libbz2.1.0.dylib"}; static const char *const f[] = {"xmlFree", "sqlite3_open", "cupsServer", "NSExceptionHandlerDomain", "BZ2_bzlibVersion"}; TURN("dlopen and dlclose") { int i = (int)(rnd(&r) % 5); void *h = dlopen(l[i], rnd(&r) & 1 ? RTLD_NOW : RTLD_LAZY); if (h) { if (i != 3 && !dlsym(h, f[i])) WRONG("dlsym", "%s", f[i]); Dl_info d; if (!dladdr((void *)loaders, &d) || !d.dli_sname && !d.dli_fname) WRONG("dladdr", "nothing"); dlclose(h); opened++; } usleep(rnd(&r) % 2000); PULSE; } rise(s); return NULL; }
int main(void) {
    @autoreleasepool {
        watch(); for (int i = 0; i < 3; i++) locks[i] = [NSObject new]; for (int i = 0; i < 4; i++) holders[i] = [NSObject new]; shared = objc_allocateClassPair([NSObject class], "Shared", 0);
        for (int i = 0; i < SELS; i++) { char n[20]; snprintf(n, sizeof n, "storm%d", i); sels[i] = sel_registerName(n); imps[i] = imp_implementationWithBlock(^int(id me) { return i; }); class_addMethod(shared, sels[i], imps[i], "i@:"); } objc_registerClassPair(shared); shared_one = [shared new];
        [Thing class]; until = seconds() + budget(25); void *(*const all[])(void *) = {owners, owners, lookers, lookers, syncers, syncers, syncers, associates, associates, makers, makers, callers, callers, swappers, throwers, throwers, poolers, poolers, loaders}; const char *only = getenv("ONLY"); // ONLY=9,10,11: these alone
        pthread_t t[32]; int n = sizeof all / sizeof *all; bool on[32]; for (long i = 0; i < n; i++) { char k[8]; snprintf(k, sizeof k, ",%ld,", i); char o[200]; snprintf(o, sizeof o, ",%s,", only ?: ""); on[i] = !only || strstr(o, k); if (on[i]) { int e = pthread_create(&t[i], NULL, all[i], (void *)i); if (e) { WRONG("pthread_create", "%s", strerror(e)); on[i] = false; } } } for (int i = 0; i < n; i++) if (on[i]) pthread_join(t[i], NULL);
        for (int i = 0; i < 4; i++) [holders[i] release];
        note("weak", "%lu objects, %lu seen alive, %lu nil", born, weak_hits, weak_nil); note("others", "%lu @synchronized, %lu associated, %lu classes made, %lu calls, %lu exchanges, %lu exceptions, %lu autoreleased, %lu dlopens", synced, assoc, classes, calls, swaps, thrown, pooled, opened);
        CHECK("every-object-ended-once", born == gone && assoc == assoc_gone && pooled == pool_gone, "weak %lu/%lu, associated %lu/%lu, pools %lu/%lu", born, gone, assoc, assoc_gone, pooled, pool_gone); for (int i = 0; i < 3; i++) if (plain[i] != exact[i]) WRONG("synchronized-count", "%lu for %lu", plain[i], exact[i]); for (int i = 0; i < 16; i++) if (objc_loadWeakRetained(&slots[i])) WRONG("weak-after-all", "slot %d", i);
        CHECK("every-exception-caught", thrown == caught && finally_ == 5 * thrown, "%lu thrown, %lu caught, %lu finally", thrown, caught, finally_); return finish("runtime-exact");
    }
}

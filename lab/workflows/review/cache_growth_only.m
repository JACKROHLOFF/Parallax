// cache_growth_only.m: does the Objective-C cache fault need a program that empties caches all the time? This one never does: classes are used for the first time while other threads
// send messages, as at the start of any program with threads. Only the runtime's own growing of caches frees any. Run with OBJC_PRINT_CACHE_SETUP=YES to count its collections.
//   clang -o t cache_growth_only.m -framework Foundation && ./t [SECONDS [exchange]]
// "exchange" is the control: it exchanges methods all the time, which empties every cache at once. If that doesn't fail either, the place where it runs can't show the fault.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#include <pthread.h>
#include <stdatomic.h>
#define SELS 40
static SEL sels[SELS]; static _Atomic(Class) now; static atomic_bool stop; static atomic_ulong wrong, sent;
static id answer(id self, SEL s) { return (id)s; }
static void *reader(void *x) { while (!stop) { Class c = now; if (!c) continue; for (int i = 0; i < SELS; i++) { id r = ((id (*)(id, SEL))objc_msgSend)((id)c, sels[i]); if (r != (id)sels[i]) wrong++; sent++; } } return NULL; }
int main(int argc, char **argv) { @autoreleasepool {
  double end = [NSDate timeIntervalSinceReferenceDate] + (argc > 1 ? atof(argv[1]) : 10); for (int i = 0; i < SELS; i++) sels[i] = sel_registerName([[NSString stringWithFormat: @"fmfSelector%d", i] UTF8String]);
  pthread_t t[4]; for (int i = 0; i < 4; i++) pthread_create(&t[i], NULL, reader, NULL); unsigned long classes = 0;
  while ([NSDate timeIntervalSinceReferenceDate] < end) { @autoreleasepool { NSString *n = [NSString stringWithFormat: @"FMFGrow%lu", classes++]; Class c = objc_allocateClassPair([NSObject class], [n UTF8String], 0); for (int i = 0; i < SELS; i++) class_addMethod(object_getClass(c), sels[i], (IMP)answer, "@@:"); objc_registerClassPair(c); now = c; if (argc > 2) for (int i = 0; i < 200; i++) { Method a = class_getClassMethod(c, sels[i % SELS]); method_exchangeImplementations(a, class_getClassMethod(c, sels[(i + 1) % SELS])); } void *m[64]; for (int i = 0; i < 64; i++) { m[i] = malloc(16 << (i % 7)); memset(m[i], 0x5a, 16 << (i % 7)); } for (int i = 0; i < 64; i++) free(m[i]); } }
  stop = true; for (int i = 0; i < 4; i++) pthread_join(t[i], NULL); printf("%s %lu classes, %lu messages, %lu wrong answers\nEND\n", wrong ? "BAD " : "ok ", classes, (unsigned long)sent, (unsigned long)wrong); return wrong != 0;
} }

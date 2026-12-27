// refwatch.dylib: put into a program with DYLD_INSERT_LIBRARIES; says every retain, release and dealloc of the objects of
// the class named in REFWATCH, with the callers, on standard error. For finding who releases too often.
#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <execinfo.h>
#include <objc/runtime.h>
#include <stdio.h>
#include <stdlib.h>

static void say(const char *what, void *object) {
    void *frames[12]; int n = backtrace(frames, 12); char line[1600]; int at = snprintf(line, sizeof line, "REF %s %p", what, object);
    for (int i = 2; i < n && at < 1400; i++) { Dl_info d; if (dladdr(frames[i], &d) && d.dli_sname) at += snprintf(line + at, sizeof line - at, " < %.60s+%ld", d.dli_sname, (long)((char *)frames[i] - (char *)d.dli_saddr)); else at += snprintf(line + at, sizeof line - at, " < %p", frames[i]); }
    fprintf(stderr, "%s\n", line);
}
static id (*oldRetain)(id, SEL); static void (*oldRelease)(id, SEL); static id (*oldAutorelease)(id, SEL); static void (*oldDealloc)(id, SEL);
static id myRetain(id s, SEL c) { say("retain", s); return oldRetain(s, c); }
static void myRelease(id s, SEL c) { say("release", s); oldRelease(s, c); }
static id myAutorelease(id s, SEL c) { say("autorelease", s); return oldAutorelease(s, c); }
static void myDealloc(id s, SEL c) { say("dealloc", s); oldDealloc(s, c); }
__attribute__((constructor)) static void start(void) {
    Class k = objc_getClass(getenv("REFWATCH") ?: "none"); fprintf(stderr, "REF watching %p\n", k); if (!k) return;
#define SWAP(old, my, name) { Method m = class_getInstanceMethod(k, sel_registerName(name)); old = (void *)method_getImplementation(m); if (!class_addMethod(k, sel_registerName(name), (IMP)my, method_getTypeEncoding(m))) method_setImplementation(m, (IMP)my); }
    SWAP(oldRetain, myRetain, "retain") SWAP(oldRelease, myRelease, "release") SWAP(oldAutorelease, myAutorelease, "autorelease") SWAP(oldDealloc, myDealloc, "dealloc")
}

#!/usr/bin/env python3
"""weak.py list            : the properties that macOS declares weak, as "Framework Class setter:" (read from objc2-generated, see get.sh)
weak.py probe FRAMEWORK... : prints a test program that sets each to an object, lets that object go and asks again

A weak property answers nil once its object is gone. One that keeps the address makes the next click call into freed memory: an alert's button after the alert, a delegate after its window.
Words of the test: "weak" as it should be, "DANGLING" still the old address, "KEEPS" the object never went (a cycle that leaks), "no setter", "not made" (no plain -init), "forgets" (never answered it)."""
import os, re, sys
from pathlib import Path

GENERATED = Path(os.environ.get("GENERATED", os.environ.get("LAB", "/srv/lab") + "/scratch/shape/generated"))


def weak():
    for f in sorted(GENERATED.glob("*/*.rs")):
        cls = None
        marked = False
        for line in f.read_text(errors="replace").split("\n"):
            m = re.match(r"\s*(?:unsafe )?impl (\w+)(?:<.*>)? \{", line) or re.match(r"\s*(?:pub )?(?:unsafe )?(?:trait|struct) (\w+)", line)
            if m:
                cls = m.group(1)
            if "topics::weak_property" in line:
                marked = True
            m = re.search(r"method\((set\w+:)\)", line)
            if m and marked:
                marked = False
                yield f.parent.name, cls, m.group(1)


HEAD = r"""#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <stdio.h>

static int gone;
@interface WeakProbeObject : NSObject
@end
@implementation WeakProbeObject
- (void)dealloc { gone = 1; [super dealloc]; }
- (NSMethodSignature *)methodSignatureForSelector:(SEL)s { return [super methodSignatureForSelector:s] ?: [NSMethodSignature signatureWithObjCTypes:"@@:"]; }
- (void)forwardInvocation:(NSInvocation *)i { void *none = 0; if ([[i methodSignature] methodReturnLength] == sizeof none) [i setReturnValue:&none]; }
@end

static const char *look(Class c, SEL set, SEL get) {
    if (!c) return "no class";
    if (!class_getInstanceMethod(c, set) || !class_getInstanceMethod(c, get)) return "no setter";
    id it = nil;
    @try { it = [[c alloc] init]; } @catch (id e) { return "not made"; }
    if (!it) return "not made";
    const char *said = "weak";
    void *address = NULL, *after = NULL;
    gone = 0;
    @try {
        @autoreleasepool {
            WeakProbeObject *o = [WeakProbeObject new];
            address = o;
            ((void (*)(id, SEL, id))objc_msgSend)(it, set, o);
            if ((void *)((id (*)(id, SEL))objc_msgSend)(it, get) != address) said = "forgets";
            [o release];
        }
        if (!gone) return "KEEPS";
        after = (void *)((id (*)(id, SEL))objc_msgSend)(it, get);
    } @catch (id e) { return "raises"; }
    return after == address ? "DANGLING" : said;
}

static const struct { const char *c, *set, *get; } all[] = {
"""
TAIL = r"""};

int main(int argc, char **argv) {
    for (int i = 0; i < FRAMEWORKS; i++) dlopen([[NSString stringWithFormat:@"/System/Library/Frameworks/%s.framework/%s", frameworks[i], frameworks[i]] fileSystemRepresentation], RTLD_NOW);
    @autoreleasepool {
        Class app = NSClassFromString(@"NSApplication");
        [app performSelector:@selector(sharedApplication)];
        int bad = 0;
        for (size_t i = 0; i < sizeof all / sizeof *all; i++) {
            const char *said = look(objc_getClass(all[i].c), sel_getUid(all[i].set), sel_getUid(all[i].get));
            bad += !strcmp(said, "DANGLING");
            printf("%-9s %s %s\n", said, all[i].c, all[i].get);
            fflush(stdout);
        }
        printf("%d of %d keep the address of an object that is gone\n", bad, (int)(sizeof all / sizeof *all));
        return bad != 0;
    }
}
"""


def getter(setter):
    name = setter[3:-1]
    return name if re.match(r"[A-Z]{2}", name) else name[0].lower() + name[1:]


if __name__ == "__main__":
    if sys.argv[1:2] == ["list"]:
        for x in sorted(set(weak())):
            print(*x)
    elif sys.argv[1:2] == ["probe"] and len(sys.argv) > 2:
        some = [x for x in sorted(set(weak())) if x[0] in sys.argv[2:]]
        print("// CFLAGS: -framework Foundation -fno-objc-arc\n// Properties that macOS's public headers declare weak answer nil once their object is gone. Written by compat/shape/weak.py.\n" + HEAD
              + "".join(f'    {{"{c}", "{s}", "{getter(s)}"}},\n' for _, c, s in some)
              + TAIL.replace("int main(", f"#define FRAMEWORKS {len(sys.argv) - 2}\nstatic const char *frameworks[] = {{{', '.join(chr(34) + f + chr(34) for f in sys.argv[2:])}}};\n\nint main(", 1))
    else:
        sys.exit(__doc__)

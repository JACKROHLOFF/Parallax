// What macOS never gives back mustn't go away here (forgiven.py). Each object is made in a pool of its own and asked for through a weak reference when the pool is empty.
#import <AppKit/AppKit.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <signal.h>
#include <setjmp.h>
static int asked, gone, silent; static const char *now; static sigjmp_buf back;
static void died(int s) { siglongjmp(back, s); }
static id give(const char *cls, const char *sel) { Class c = objc_getClass(cls); SEL s = sel_registerName(sel); return c && class_respondsToSelector(object_getClass(c), s) ? ((id (*)(id, SEL))objc_msgSend)(c, s) : nil; }
static void ask(const char *what, id (^make)(void)) {
	id weak = nil; char name[100] = "nothing"; now = what;
	int s = sigsetjmp(back, 1); if (s) { printf("SIGNAL %d %s\n", s, what); return; }
	@autoreleasepool { @try { id o = make(); if (o) { snprintf(name, sizeof name, "%s", object_getClassName(o)); objc_storeWeak(&weak, o); } } @catch (id e) { snprintf(name, sizeof name, "an exception"); } }
	if (!strcmp(name, "nothing") || !strcmp(name, "an exception")) { silent++; printf("SILENT %s: %s\n", what, name); return; }
	asked++; BOOL there; @autoreleasepool { there = objc_loadWeak(&weak) != nil; } objc_storeWeak(&weak, nil);
	if (!there) { gone++; printf("GONE %s: a %s\n", what, name); }
}
#define ASK(what, ...) ask(what, ^id { return __VA_ARGS__; })
@interface Planted : NSObject @end
@implementation Planted @end
int main(void) {
	setvbuf(stdout, NULL, _IOLBF, 0); for (int s = 1; s < 32; s++) if (s == SIGSEGV || s == SIGBUS || s == SIGILL || s == SIGABRT || s == SIGTRAP) signal(s, died);
	@autoreleasepool { [NSApplication sharedApplication]; }
	// Planted: one that goes, one that stays. If the first isn't found, or the second is, the rest says nothing.
	ask("planted: goes", ^id { return [[[Planted alloc] init] autorelease]; }); static id kept; kept = [[Planted alloc] init]; ask("planted: stays", ^id { return kept; });
	if (gone != 1 || asked != 2) { printf("THE QUESTION ITSELF IS WRONG\n"); return 3; }
//ASK
	printf("finished\t%d asked, %d gone, %d silent\n", asked - 2, gone - 1, silent);
	return 0;
}

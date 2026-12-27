// (setFrameAutosaveName:nil raises NSInternalInconsistencyException.) When setFrameAutosaveName: says no, and what a window says of itself before, while and after it is shown. No window becomes visible for longer than a moment. clang -framework AppKit
#import <AppKit/AppKit.h>
static NSWindow *made(NSUInteger mask) { NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:mask backing:2 defer:NO]; w.releasedWhenClosed = NO; return w; }
static void say(const char *n, NSWindow *w) { printf("%s: visible %d occlusion %lu zoomed %d number>0 %d listed %d canKey %d canMain %d key %d screen %d backing %lu name '%s'\n", n, w.isVisible, (unsigned long)w.occlusionState, w.isZoomed, w.windowNumber > 0, [NSApp.windows containsObject:w], w.canBecomeKeyWindow, w.canBecomeMainWindow, w.isKeyWindow, w.screen != nil, (unsigned long)w.backingType, [w.frameAutosaveName UTF8String]); }
int main(void) { setvbuf(stdout, NULL, _IOLBF, 0); @autoreleasepool { [NSApplication sharedApplication];
    NSUserDefaults *u = [NSUserDefaults standardUserDefaults]; for (NSString *n in @[@"one", @"two"]) [u removeObjectForKey:[@"NSWindow Frame " stringByAppendingString:n]];
    NSWindow *a = made(15), *b = made(15); say("fresh", a);
    printf("first %d\n", [a setFrameAutosaveName:@"one"]); printf("saved at once: %s\n", [[u stringForKey:@"NSWindow Frame one"] length] ? "yes" : "no");
    printf("the same again %d\n", [a setFrameAutosaveName:@"one"]); printf("another window, neither shown %d\n", [b setFrameAutosaveName:@"one"]); say("second", b);
    [a orderFront:nil]; say("shown", a); printf("another window, the first shown %d\n", [b setFrameAutosaveName:@"one"]); [b orderFront:nil]; NSWindow *c = made(15); printf("a third, two shown %d\n", [c setFrameAutosaveName:@"one"]); say("third", c);
    [a orderOut:nil]; say("out", a); printf("after orderOut %d\n", [c setFrameAutosaveName:@"one"]); [b close]; [a close]; say("closed", a); printf("after close %d\n", [c setFrameAutosaveName:@"one"]);
    printf("empty %d\n", [c setFrameAutosaveName:@""]); say("empty name", c);
    [a setFrameAutosaveName:@"two"]; printf("using name two %d, unknown %d, empty %d\n", [c setFrameUsingName:@"two"], [c setFrameUsingName:@"never"], [c setFrameUsingName:@""]);
    for (NSNumber *m in @[@0, @1, @3, @7, @15, @(15 | 32768), @128, @16, @8]) { NSWindow *w = made(m.unsignedIntegerValue); char n[40]; snprintf(n, 40, "mask %lu", m.unsignedLongValue); say(n, w); }
} return 0; }

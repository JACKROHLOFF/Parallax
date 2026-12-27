// When the panel with the keyboard goes and only panels are left, the next of them gets the keyboard, and the application stays active.
// Before, nobody was key, the application gave up being active a moment later, and no window that was shown afterwards became key.
// Evidence: border recordings of apps on macOS 27.3.1 (parallel/laws: -[NSPanel orderOut:] asks other windows -canBecomeKeyWindow; windowDidResignKey: then windowDidBecomeKey: inside the call).
#import <AppKit/AppKit.h>
#include <stdio.h>
static int failures;
static void ok(BOOL y, const char *what) { printf("%s %s\n", y ? "ok" : "FAIL", what); if (!y) failures++; }
static void turn(void) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.15]]; }
static id make(Class c, NSString *t, NSUInteger more) {
    id w = [[c alloc] initWithContentRect: NSMakeRect(100, 100, 300, 200) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | more backing: NSBackingStoreBuffered defer: NO]; [w setReleasedWhenClosed: NO]; [w setHidesOnDeactivate: NO]; [w setTitle: t]; return w;
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching]; [NSApp activateIgnoringOtherApps: YES]; turn();
    NSPanel *first = make([NSPanel class], @"first", 0), *second = make([NSPanel class], @"second", 0); NSWindow *window = make([NSWindow class], @"window", 0);
    [first makeKeyAndOrderFront: nil]; turn(); [second makeKeyAndOrderFront: nil]; turn(); ok([NSApp keyWindow] == second, "control: the second panel has the keyboard");
    [second orderOut: nil]; ok([NSApp keyWindow] == first, "ordered out: the first panel gets it"); turn(); ok([NSApp isActive], "the application stays active");
    [second makeKeyAndOrderFront: nil]; turn(); [second close]; ok([NSApp keyWindow] == first, "closed: the first panel gets it"); turn(); ok([NSApp isActive], "the application stays active then too");
    [window orderBack: nil]; [second makeKeyAndOrderFront: nil]; turn(); [second orderOut: nil]; ok([NSApp keyWindow] == window, "an ordinary window comes before a panel, also from behind"); ok([NSApp mainWindow] == window, "and is main");
    printf("%d failures\n", failures);
} return failures != 0; }

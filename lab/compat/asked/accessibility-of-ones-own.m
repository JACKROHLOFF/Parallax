// What an app says about itself through the accessibility API, asked by the app itself (no permission needed): the subrole of each kind of window, action names, attributes, and which errors come back for what isn't there.
// Build: xcrun clang -w -framework AppKit accessibility-of-ones-own.m
#import <AppKit/AppKit.h>
#include <stdio.h>
#include <sys/wait.h>
static NSString *words(id v) {
    if (!v) return @"nil";
    if ([v isKindOfClass: [NSArray class]]) return [NSString stringWithFormat: @"[%@]", [v componentsJoinedByString: @" "]];
    return [v description];
}
static id get(AXUIElementRef e, NSString *name, AXError *error) {
    CFTypeRef v = NULL; AXError r = AXUIElementCopyAttributeValue(e, (CFStringRef)name, &v);
    if (error) *error = r;
    return [(id)v autorelease];
}
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular];
        [NSApp finishLaunching];
        printf("trusted: %d\n", AXIsProcessTrusted());
        struct { const char *what; Class class; NSUInteger mask; NSInteger level; } kinds[] = {
            {"titled", [NSWindow class], 1}, {"titled closable", [NSWindow class], 3}, {"titled closable miniaturizable", [NSWindow class], 7}, {"titled resizable", [NSWindow class], 9}, {"titled closable resizable", [NSWindow class], 11},
            {"all four", [NSWindow class], 15}, {"all four, floating level", [NSWindow class], 15, 3}, {"borderless", [NSWindow class], 0}, {"borderless resizable", [NSWindow class], 8}, {"borderless, floating level", [NSWindow class], 0, 3},
            {"borderless, pop-up menu level", [NSWindow class], 0, 101}, {"full size content", [NSWindow class], 15 | 1 << 15}, {"textured", [NSWindow class], 15 | 1 << 8},
            {"panel titled", [NSPanel class], 1}, {"panel titled closable", [NSPanel class], 3}, {"panel titled resizable", [NSPanel class], 11}, {"panel all four", [NSPanel class], 15}, {"panel borderless", [NSPanel class], 0},
            {"utility panel", [NSPanel class], 1 | 16}, {"utility panel closable", [NSPanel class], 3 | 16}, {"utility panel all", [NSPanel class], 15 | 16}, {"non-activating panel", [NSPanel class], 3 | 128}, {"HUD panel", [NSPanel class], 3 | 16 | 1 << 13},
            {"document-modal panel", [NSPanel class], 1 | 64}};
        AXUIElementRef app = AXUIElementCreateApplication(getpid());
        NSMutableArray *windows = [NSMutableArray array];
        for (int i = 0; i < sizeof kinds / sizeof *kinds; i++) {
            NSWindow *w = [[kinds[i].class alloc] initWithContentRect: NSMakeRect(200, 200, 240, 160) styleMask: kinds[i].mask backing: 2 defer: NO];
            [w setReleasedWhenClosed: NO]; [w setTitle: @"Kind"]; if (kinds[i].level) [w setLevel: kinds[i].level];
            [w orderFrontRegardless];
            printf("window %s | role %s | subrole %s | modal %d | enabled %d | actions %s\n", kinds[i].what, words([w accessibilityRole]).UTF8String, words([w accessibilitySubrole]).UTF8String, [w isAccessibilityModal], [w isAccessibilityEnabled], words([w accessibilityActionNames]).UTF8String);
            [w orderOut: nil];
        }
        NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(200, 200, 340, 260) styleMask: 15 backing: 2 defer: NO];
        [w setTitle: @"Main"];
        NSArray *controls = @[[NSButton buttonWithTitle: @"Push" target: nil action: @selector(terminate:)], [NSButton buttonWithTitle: @"No action" target: nil action: NULL], [NSButton checkboxWithTitle: @"Check" target: nil action: NULL], [NSButton radioButtonWithTitle: @"Radio" target: nil action: NULL],
            [NSTextField textFieldWithString: @"field"], [NSTextField labelWithString: @"label"], [[[NSSlider alloc] initWithFrame: NSMakeRect(0, 0, 100, 20)] autorelease], [[[NSPopUpButton alloc] initWithFrame: NSMakeRect(0, 0, 100, 24)] autorelease],
            [[[NSStepper alloc] initWithFrame: NSMakeRect(0, 0, 20, 24)] autorelease], [[[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 60, 60)] autorelease], [[[NSImageView alloc] initWithFrame: NSMakeRect(0, 0, 20, 20)] autorelease], [[[NSProgressIndicator alloc] initWithFrame: NSMakeRect(0, 0, 60, 20)] autorelease],
            [[[NSView alloc] initWithFrame: NSMakeRect(0, 0, 10, 10)] autorelease], [NSSegmentedControl segmentedControlWithLabels: @[@"a", @"b"] trackingMode: 0 target: nil action: NULL], [[[NSComboBox alloc] initWithFrame: NSMakeRect(0, 0, 90, 26)] autorelease], [[[NSSearchField alloc] initWithFrame: NSMakeRect(0, 0, 90, 26)] autorelease]];
        for (NSView *v in controls) [w.contentView addSubview: v];
        [w makeKeyAndOrderFront: nil];
        for (NSView *v in controls) {
            id e = NSAccessibilityUnignoredDescendant(v);
            printf("control %s | element %s | role %s | subrole %s | actions %s | label %s | title %s | value %s\n", NSStringFromClass([v class]).UTF8String, NSStringFromClass([e class]).UTF8String, words([e accessibilityRole]).UTF8String, words([e accessibilitySubrole]).UTF8String,
                   words([e accessibilityActionNames]).UTF8String, words([e accessibilityLabel]).UTF8String, words([e accessibilityTitle]).UTF8String, words([e accessibilityValue]).UTF8String);
        }
        [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.5]];
        // the C interface on this very process, from another thread while the main one runs
        __block BOOL done = NO;
        dispatch_async(dispatch_get_global_queue(0, 0), ^{
            AXError error; CFArrayRef names = NULL;
            error = AXUIElementCopyAttributeNames(app, &names); printf("app's attribute names: error %d %s\n", error, words((id)names).UTF8String);
            id windowsOf = get(app, @"AXWindows", &error); printf("app's windows: error %d, %lu\n", error, (unsigned long)[windowsOf count]);
            AXUIElementRef one = (AXUIElementRef)[windowsOf firstObject];
            if (one) {
                error = AXUIElementCopyAttributeNames(one, &names); printf("a window's attribute names: error %d %s\n", error, words((id)names).UTF8String);
                printf("AXSubrole %s\n", words(get(one, @"AXSubrole", &error)).UTF8String);
                get(one, @"AXNothing", &error); printf("an attribute that doesn't exist: error %d\n", error);
                get(one, @"AXSelectedText", &error); printf("an attribute that a window doesn't have: error %d\n", error);
                CFTypeRef v = NULL;
                error = AXUIElementCopyParameterizedAttributeValue(one, CFSTR("AXNothingForRange"), CFSTR("x"), &v); printf("a parameterized attribute that doesn't exist: error %d\n", error);
                error = AXUIElementSetAttributeValue(one, CFSTR("AXRole"), CFSTR("x")); printf("setting the role: error %d\n", error);
                error = AXUIElementSetAttributeValue(one, CFSTR("AXNothing"), CFSTR("x")); printf("setting what doesn't exist: error %d\n", error);
                error = AXUIElementSetAttributeValue(one, CFSTR("AXPosition"), CFSTR("x")); printf("setting the place to a string: error %d\n", error);
                error = AXUIElementPerformAction(one, CFSTR("AXPress")); printf("pressing a window: error %d\n", error);
                error = AXUIElementPerformAction(one, CFSTR("AXNothing")); printf("an action that doesn't exist: error %d\n", error);
                CFArrayRef some = NULL; CFIndex count = -1;
                error = AXUIElementGetAttributeValueCount(one, CFSTR("AXTitle"), &count); printf("the count of the title: error %d, %ld\n", error, count);
                error = AXUIElementCopyAttributeValues(one, CFSTR("AXTitle"), 0, 1, &some); printf("some values of the title: error %d\n", error);
                error = AXUIElementCopyAttributeValues(one, CFSTR("AXChildren"), 1000, 1, &some); printf("children from 1000 on: error %d, %ld\n", error, some ? CFArrayGetCount(some) : -1);
                CFStringRef text = NULL;
                error = AXUIElementCopyActionDescription(one, CFSTR("AXRaise"), &text); printf("what raising is called: error %d %s\n", error, words((id)text).UTF8String);
                text = NULL; error = AXUIElementCopyActionDescription(one, CFSTR("AXNothing"), &text); printf("what a missing action is called: error %d %s\n", error, words((id)text).UTF8String);
            }
            error = AXUIElementCopyAttributeValue(app, NULL, NULL); printf("no name: error %d\n", error);
            pid_t gone = fork(); if (!gone) _exit(0); waitpid(gone, NULL, 0);
            AXUIElementRef dead = AXUIElementCreateApplication(gone); get(dead, @"AXWindows", &error); printf("a process that has ended: error %d\n", error);
            pid_t quiet = fork(); if (!quiet) { sleep(20); _exit(0); } usleep(100000);
            NSDate *begin = [NSDate date]; AXUIElementRef mute = AXUIElementCreateApplication(quiet); get(mute, @"AXWindows", &error); printf("a process without a user interface: error %d after %.1f s\n", error, -begin.timeIntervalSinceNow); kill(quiet, 9);
            begin = [NSDate date]; get(AXUIElementCreateApplication(1), @"AXWindows", &error); printf("launchd: error %d after %.1f s\n", error, -begin.timeIntervalSinceNow);
            done = YES;
        });
        while (!done) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]];
    }
    return 0;
}

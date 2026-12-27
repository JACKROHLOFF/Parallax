// Needs a window server. Build without ARC.
#import <AppKit/AppKit.h>
#include <stdio.h>

static void dispatchFor(NSTimeInterval seconds) {
    NSDate *deadline = [NSDate dateWithTimeIntervalSinceNow:seconds];
    do {
        NSEvent *event = [NSApp nextEventMatchingMask:NSEventMaskAny
                                          untilDate:deadline
                                             inMode:NSDefaultRunLoopMode
                                            dequeue:YES];
        if (event != nil)
            [NSApp sendEvent:event];
    } while ([deadline timeIntervalSinceNow] > 0);
}

static NSWindow *newWindow(Class windowClass, NSString *title, NSRect frame) {
    NSWindow *window = [[windowClass alloc] initWithContentRect:frame
                                                    styleMask:NSWindowStyleMaskTitled
                                                      backing:NSBackingStoreBuffered
                                                        defer:NO];
    [window setReleasedWhenClosed:NO];
    [window setTitle:title];
    return window;
}

static BOOL endSheet(NSWindow *parent, NSWindow *other, NSModalResponse response,
                     BOOL endInBackground, BOOL *observed) {
    [parent makeKeyAndOrderFront:nil];
    dispatchFor(0.25);

    NSWindow *sheet = newWindow([NSWindow class], @"Attached sheet", NSMakeRect(0, 0, 160, 100));
    __block NSUInteger completions = 0;
    __block NSModalResponse result = NSModalResponseAbort;
    [parent beginSheet:sheet completionHandler:^(NSModalResponse returned) {
        completions++;
        result = returned;
    }];
    dispatchFor(0.4);
    BOOL sheetBecameKey = [NSApp keyWindow] == sheet;
    if (endInBackground) {
        [other makeKeyAndOrderFront:nil];
        dispatchFor(0.4);
    }
    NSWindow *expected = endInBackground ? other : parent;
    BOOL start = sheetBecameKey && [parent attachedSheet] == sheet &&
                 [NSApp keyWindow] == (endInBackground ? other : sheet);
    [parent endSheet:sheet returnCode:response];
    dispatchFor(0.6);
    BOOL passed = start && [parent attachedSheet] == nil &&
        [NSApp keyWindow] == expected && completions == 1 && result == response;
    printf("%s %s (key=%s, completions=%lu, response=%ld)\n",
           !start ? "SKIP" : passed ? "PASS" : "FAIL",
           endInBackground ? "leave focus with the other window" :
           response == NSModalResponseOK ? "accept returns focus to the panel" :
           "cancel returns focus to the panel",
           [[[NSApp keyWindow] title] UTF8String] ?: "(none)",
           (unsigned long)completions, (long)result);
    *observed = start;
    [sheet orderOut:nil];
    [sheet release];
    return passed;
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        [NSApp finishLaunching];
        NSWindow *other = newWindow([NSWindow class], @"Main window", NSMakeRect(150, 200, 350, 260));
        NSWindow *panel = newWindow([NSPanel class], @"Modeless panel", NSMakeRect(220, 220, 260, 200));
        [other makeKeyAndOrderFront:nil];
        dispatchFor(0.25);

        BOOL sawAccept, sawCancel, sawBackground;
        BOOL accept = endSheet(panel, other, NSModalResponseOK, NO, &sawAccept);
        BOOL cancel = endSheet(panel, other, NSModalResponseCancel, NO, &sawCancel);
        BOOL background = endSheet(panel, other, NSModalResponseCancel, YES, &sawBackground);
        [panel close];
        [other close];
        [panel release];
        [other release];
        if ((sawAccept && !accept) || (sawCancel && !cancel) || (sawBackground && !background))
            return 1;
        return sawAccept && sawCancel && sawBackground ? 0 : 77;
    }
}

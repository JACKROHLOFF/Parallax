// What selectedSegment says of a control in which several segments can be on, after each is switched on and off, by the program and by a click. clang -framework AppKit
#import <AppKit/AppKit.h>
#include <stdio.h>

static void tell(NSSegmentedControl *c, const char *what) {
    printf("%-28s selected %ld  on ", what, (long) c.selectedSegment);
    for (NSInteger i = 0; i < c.segmentCount; i++) printf("%d", [c isSelectedForSegment: i]);
    printf("  value %s\n", [[[c objectValue] description] UTF8String] ?: "nil");
}

static void click(NSSegmentedControl *c, NSInteger i) {
    NSPoint p = [c convertPoint: NSMakePoint(20 + 40 * i, NSMidY(c.bounds)) toView: nil];
    NSEvent *(^e)(NSEventType) = ^(NSEventType t) {
        return [NSEvent mouseEventWithType: t location: p modifierFlags: 0 timestamp: NSProcessInfo.processInfo.systemUptime windowNumber: c.window.windowNumber context: nil eventNumber: 0 clickCount: 1 pressure: 1];
    };
    [NSApp postEvent: e(NSEventTypeLeftMouseUp) atStart: NO];
    [c mouseDown: e(NSEventTypeLeftMouseDown)];
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 300, 80) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
        for (int by = 0; by < 2; by++)
            for (int mode = 0; mode < 3; mode++) {
                NSSegmentedControl *c = [[NSSegmentedControl alloc] initWithFrame: NSMakeRect(10, 20, 220, 24)];
                c.segmentCount = 5; c.trackingMode = (NSSegmentSwitchTracking) mode;
                for (int i = 0; i < 5; i++) { [c setLabel: [NSString stringWithFormat: @"%d", i] forSegment: i]; [c setWidth: 38 forSegment: i]; }
                [w.contentView addSubview: c]; [w orderFront: nil];
                printf("== %s, mode %d\n", by ? "clicks" : "program", mode); tell(c, "new");
                int steps[] = {1, 3, 4, 0, 4, 3, 0, 1, 2, 2};
                for (int k = 0; k < 10; k++) {
                    char name[40]; int i = steps[k]; BOOL on = [c isSelectedForSegment: i];
                    if (by) { click(c, i); snprintf(name, sizeof(name), "click %d", i); }
                    else { [c setSelected: !on forSegment: i]; snprintf(name, sizeof(name), "%d %s", i, on ? "off" : "on"); }
                    tell(c, name);
                }
                c.selectedSegment = 2; tell(c, "selectedSegment = 2"); c.selectedSegment = -1; tell(c, "selectedSegment = -1");
                [c removeFromSuperview];
            }
    }
    return 0;
}

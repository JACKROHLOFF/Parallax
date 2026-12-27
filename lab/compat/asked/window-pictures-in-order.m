// CGWindowListCreateImageFromArray: which of two windows of the same place is in front, the first or the last of the array, and does the order on the screen count? Three windows of our own, red, green and blue, one above the other.
// Build: xcrun clang -w -mmacosx-version-min=14.0 -framework AppKit window-pictures-in-order.m   (needs the permission to record the screen: it only takes pictures of its own windows)
#import <AppKit/AppKit.h>
#include <stdio.h>
static const char *colour(CGImageRef image) {
    if (!image) return "no picture";
    unsigned char p[4] = {0}; CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
    CGContextRef c = CGBitmapContextCreate(p, 1, 1, 8, 4, space, kCGImageAlphaPremultipliedLast);
    CGContextDrawImage(c, CGRectMake(0, 0, 1, 1), image);
    static char text[64]; snprintf(text, sizeof text, "%s (%d %d %d %d), %zu x %zu", p[0] > 200 && p[1] < 100 ? "red" : p[1] > 200 && p[0] < 120 ? "green" : p[2] > 200 ? "blue" : "something else", p[0], p[1], p[2], p[3], CGImageGetWidth(image), CGImageGetHeight(image));
    return text;
}
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        [NSApplication sharedApplication]; [NSApp setActivationPolicy: 0]; [NSApp finishLaunching];
        printf("may record the screen: %d\n", CGPreflightScreenCaptureAccess());
        const void *id[3]; NSColor *colours[] = {NSColor.redColor, NSColor.greenColor, NSColor.blueColor};
        for (int i = 0; i < 3; i++) {
            NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 120, 120, 80) styleMask: 0 backing: 2 defer: NO];
            w.backgroundColor = colours[i]; w.level = 3 + i; [w orderFrontRegardless]; id[i] = (void *)(uintptr_t)w.windowNumber;
        }
        [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 1]];
        printf("on the screen from below: red, green, blue\n");
        int orders[][3] = {{0, 1, 2}, {2, 1, 0}, {1, 0, 2}, {1, 2, 0}, {0, -1, -1}, {0, 1, -1}, {1, 0, -1}};
        for (int i = 0; i < 7; i++) {
            const void *some[3]; int n = 0; printf("array:");
            for (int k = 0; k < 3; k++) if (orders[i][k] >= 0) { some[n++] = id[orders[i][k]]; printf(" %s", (const char *[]){"red", "green", "blue"}[orders[i][k]]); }
            CFArrayRef a = CFArrayCreate(NULL, some, n, NULL);
            printf(" -> %s\n", colour(CGWindowListCreateImageFromArray(CGRectNull, a, kCGWindowImageBoundsIgnoreFraming)));
        }
        CGWindowID green = (CGWindowID)(uintptr_t)id[1];
        CGRect there = CGRectMake(110, NSScreen.screens[0].frame.size.height - 190, 20, 20);
        printf("including the green window only -> %s\n", colour(CGWindowListCreateImage(CGRectNull, kCGWindowListOptionIncludingWindow, green, kCGWindowImageBoundsIgnoreFraming)));
        printf("on screen above the green window -> %s\n", colour(CGWindowListCreateImage(there, kCGWindowListOptionOnScreenAboveWindow, green, 0)));
        printf("above it and itself -> %s\n", colour(CGWindowListCreateImage(there, kCGWindowListOptionOnScreenAboveWindow | kCGWindowListOptionIncludingWindow, green, 0)));
        printf("only itself and what is below, within its place -> %s\n", colour(CGWindowListCreateImage(there, kCGWindowListOptionOnScreenBelowWindow | kCGWindowListOptionIncludingWindow, green, 0)));
    }
    return 0;
}

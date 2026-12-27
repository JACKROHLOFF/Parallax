// guest test: a window's ratio, its content's ratio and its steps are three settings that don't disturb one another.
// Where the right answer comes from: NSWindow documentation: resizeIncrements is 1 by 1 by default; setting an aspect ratio "restricts the user's resizing" by proportion, steps by points; "Aspect ratio and resize increments are mutually exclusive: setting one attribute cancels the setting of the other",
// so only the ratio's own value after setting it, and the steps' own value after setting them, are asked. To be checked on a Mac: that a ratio is read back as it was set (16 by 9, not 1 by 0.5625).
// NEEDS WINDOWS: a window object, never shown.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 320, 180) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing: NSBackingStoreBuffered defer: YES];
    same("control: steps at first", NSStringFromSize([w resizeIncrements]), @"{1, 1}");
    [w setResizeIncrements: NSMakeSize(10, 20)]; same("steps are read back", NSStringFromSize([w resizeIncrements]), @"{10, 20}");
    same("steps are no ratio", NSStringFromSize([w aspectRatio]), @"{0, 0}");
    [w setAspectRatio: NSMakeSize(16, 9)]; same("a ratio is read back", NSStringFromSize([w aspectRatio]), @"{16, 9}");
    [w setContentAspectRatio: NSMakeSize(4, 3)]; same("a content ratio is read back", NSStringFromSize([w contentAspectRatio]), @"{4, 3}");
    [w setResizeIncrements: NSMakeSize(1, 1)]; same("steps of one end the ratio", NSStringFromSize([w resizeIncrements]), @"{1, 1}");
} return end(); }

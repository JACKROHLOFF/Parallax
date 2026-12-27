// The standard About panel shows what macOS 27.3's shows, in its words, its order and its size: icon, name, "Version 1.2 (34)", copyright, an empty text. Recorded in 192 programs; the panel is 138 points
// high without a copyright and 21 more with one line of it. A version that begins with a letter stands without the word "Version" (recorded in MacVim). Needs a window server.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <string.h>

static int failures;
static void texts(NSView *view, NSMutableArray *out) {
    if ([view isHidden]) return;
    if ([view isKindOfClass: [NSTextField class]]) [out addObject: [(NSTextField *) view stringValue]];
    else if ([view isKindOfClass: [NSTextView class]]) [out addObject: [(NSTextView *) view string]];
    else for (NSView *sub in [view subviews]) texts(sub, out);
}

static void shows(NSString *version, NSString *build, NSString *copyright, const char *wanted, int height) {
    NSMutableArray *found = [NSMutableArray array]; NSWindow *panel = nil;
    [NSApp orderFrontStandardAboutPanelWithOptions: [NSDictionary dictionaryWithObjectsAndKeys: @"Name", @"ApplicationName", version, @"ApplicationVersion", build, @"Version", copyright, @"Copyright", nil]];
    for (NSWindow *w in [NSApp windows]) if ([w isVisible] && [w isKindOfClass: [NSPanel class]]) panel = w;
    if (panel == nil) { printf("FAIL: no panel\n"); failures++; return; }
    texts([panel contentView], found);
    const char *here = [[found componentsJoinedByString: @"|"] UTF8String]; NSSize size = [[panel contentView] frame].size;
    if (strcmp(here, wanted) != 0) { printf("FAIL: \"%s\", on macOS \"%s\"\n", here, wanted); failures++; }
    if ((int) size.width != 284 || (int) size.height != height) { printf("FAIL: %g x %g, on macOS 284 x %d\n", size.width, size.height, height); failures++; }
    [panel orderOut: nil];
}

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    shows(@"1.2", @"34", @"Copyright 2026 A", "Name|Version 1.2 (34)|Copyright 2026 A|", 159);
    shows(@"1.2", @"34", @"", "Name|Version 1.2 (34)|", 138);
    shows(@"MacVim r184", @"34", @"", "Name|MacVim r184 (34)|", 138);
    printf("%s\n", failures ? "FAIL" : "PASS");
    return failures != 0;
} }

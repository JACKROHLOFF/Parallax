// clang -framework AppKit appkit-browser-no-own-size.m -o t && ./t
// A window with a browser above a bar, laid out by constraints, keeps the height it was given, and the browser takes what the bar leaves.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    int failures = 0;
    NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 600, 400) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing: NSBackingStoreBuffered defer: NO];
    NSView *content = [w contentView], *bar = [[NSView alloc] initWithFrame: NSZeroRect];
    NSBrowser *b = [[NSBrowser alloc] initWithFrame: NSMakeRect(0, 0, 100, 100)];
    for (NSView *v in @[ b, bar ]) { [v setTranslatesAutoresizingMaskIntoConstraints: NO]; [content addSubview: v]; }
    [NSLayoutConstraint activateConstraints: @[ [[b topAnchor] constraintEqualToAnchor: [content topAnchor]], [[b leadingAnchor] constraintEqualToAnchor: [content leadingAnchor]], [[b trailingAnchor] constraintEqualToAnchor: [content trailingAnchor]],
        [[bar topAnchor] constraintEqualToAnchor: [b bottomAnchor]], [[bar bottomAnchor] constraintEqualToAnchor: [content bottomAnchor]], [[bar heightAnchor] constraintEqualToConstant: 32], [[bar leadingAnchor] constraintEqualToAnchor: [content leadingAnchor]], [[bar trailingAnchor] constraintEqualToAnchor: [content trailingAnchor]] ]];
    [w layoutIfNeeded];
    if (NSHeight([[w contentView] frame]) != 400) { printf("FAIL the window's content is %g high\n", NSHeight([[w contentView] frame])); failures++; }
    if (NSHeight([b frame]) != 368) { printf("FAIL the browser is %g high\n", NSHeight([b frame])); failures++; }
    puts(failures ? "FAILED" : "PASS");
    return failures != 0;
} }

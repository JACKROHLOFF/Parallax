// CFLAGS: -framework AppKit
// clang -framework AppKit text-view-insets.m -o text-view-insets && ./text-view-insets > text-view-insets.macos
// When does a text view change its size, and tell of it, while the inset of its text container changes? Editors that center their text set the inset from the notification of
// the changed frame. Each line: what was done, the frame, the container's size, and how many notifications came at once.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int told, inside;
static BOOL centers;

@interface Watcher : NSObject
@end
@implementation Watcher
- (void) changed: (NSNotification *) note {
    told++;
    NSTextView *view = [note object];
    if (centers && inside < 40) {
        inside++;
        CGFloat width = [view frame].size.width;
        [view setTextContainerInset: NSMakeSize(width > 300 ? floor((width - 300) / 2) : 10, 5)];
        inside--;
    }
}
@end

static void say(const char *what, NSTextView *view) {
    NSRect f = [view frame];
    NSSize c = [[view textContainer] containerSize];
    printf("%s: frame %g x %g, container %g x %g, inset %g %g, origin %g %g, told %d\n", what, f.size.width, f.size.height, c.width, c.height, [view textContainerInset].width,
           [view textContainerInset].height, [view textContainerOrigin].x, [view textContainerOrigin].y, told);
    fflush(stdout);
    told = 0;
}

static void run(const char *name, BOOL horizontally, BOOL inScrollView) {
    printf("-- %s\n", name);
    centers = NO, told = 0;
    NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 500, 300) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing: NSBackingStoreBuffered defer: YES];
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 500, 300)];
    NSTextView *view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 500, 300)];
    [view setFont: [NSFont fontWithName: @"Helvetica" size: 12]];
    [view setVerticallyResizable: YES];
    [view setHorizontallyResizable: horizontally];
    [view setMaxSize: NSMakeSize(1e7, 1e7)];
    [view setAutoresizingMask: NSViewWidthSizable];
    [[view textContainer] setWidthTracksTextView: YES];
    NSMutableString *text = [NSMutableString string];
    for (int i = 0; i < 60; i++)
        [text appendFormat: @"This is line %d of a text that is long enough to be wrapped when there is little room for it.\n", i];
    [view setString: text];
    if (inScrollView) {
        [scroll setDocumentView: view];
        [[window contentView] addSubview: scroll];
    } else {
        [[window contentView] addSubview: view];
    }
    [[view layoutManager] ensureLayoutForTextContainer: [view textContainer]];
    Watcher *watcher = [Watcher new];
    [view setPostsFrameChangedNotifications: YES];
    [[NSNotificationCenter defaultCenter] addObserver: watcher selector: @selector(changed:) name: NSViewFrameDidChangeNotification object: view];
    say("at first", view);
    [view setTextContainerInset: NSMakeSize(50, 5)];
    say("inset 50", view);
    [view setTextContainerInset: NSMakeSize(50, 5)];
    say("the same again", view);
    [view setTextContainerInset: NSMakeSize(10, 5)];
    say("inset 10", view);
    [[view layoutManager] ensureLayoutForTextContainer: [view textContainer]];
    say("after layout", view);
    [view sizeToFit];
    say("after sizeToFit", view);
    centers = YES;
    [scroll setFrameSize: NSMakeSize(480, 300)];
    say("narrower, with the text centered", view);
    [view setTextContainerInset: NSMakeSize(20, 5)];
    say("inset 20, with the text centered", view);
    [[view layoutManager] ensureLayoutForTextContainer: [view textContainer]];
    say("after layout", view);
    [[NSNotificationCenter defaultCenter] removeObserver: watcher];
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        run("in a scroll view", NO, YES);
        run("in a scroll view, horizontally resizable", YES, YES);
        run("alone", NO, NO);
    }
    return 0;
}

// guest test: while the user drags a window's edge, the window, its views and the delegate are told, and the rules for its size are kept.
// Where the right answer comes from: NSWindow documentation (windowWillStartLiveResize:, windowDidEndLiveResize:, inLiveResize, windowWillResize:toSize:, contentAspectRatio) and NSView (viewWillStartLiveResize, viewDidEndLiveResize).
// NEEDS WINDOWS: yes, and a hand: a harness drags the lower right corner of the window (its frame is printed), or a person does, within 20 seconds. Without a drag it prints SKIP and leaves with 77. A window manager that tiles has to float the window first.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static int starts, ends, viewStarts, viewEnds, asked, during, outside;
@interface Watcher : NSObject <NSWindowDelegate> @end
@implementation Watcher
- (void) windowWillStartLiveResize: (NSNotification *) n { starts++; }
- (void) windowDidEndLiveResize: (NSNotification *) n { ends++; }
- (void) windowDidResize: (NSNotification *) n { if ([[n object] inLiveResize]) during++; else outside++; }
- (NSSize) windowWillResize: (NSWindow *) w toSize: (NSSize) s { asked++; return s; }
@end
@interface Pane : NSView @end
@implementation Pane
- (void) viewWillStartLiveResize { [super viewWillStartLiveResize]; viewStarts++; }
- (void) viewDidEndLiveResize { [super viewDidEndLiveResize]; viewEnds++; }
@end
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching];
    NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(200, 300, 400, 200) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing: NSBackingStoreBuffered defer: NO];
    Watcher *d = [Watcher new]; [w setDelegate: d]; [w setContentView: [[Pane alloc] initWithFrame: NSMakeRect(0, 0, 400, 200)]]; [w setContentAspectRatio: NSMakeSize(2, 1)]; [w setTitle: @"drag my corner"];
    [NSApp activateIgnoringOtherApps: YES]; [w makeKeyAndOrderFront: nil];
    NSDate *limit = [NSDate dateWithTimeIntervalSinceNow: 20]; NSDate *still = nil; BOOL ready = NO; int before = 0;
    while ([limit timeIntervalSinceNow] > 0) { @autoreleasepool {
        NSEvent *e = [NSApp nextEventMatchingMask: NSEventMaskAny untilDate: [NSDate dateWithTimeIntervalSinceNow: 0.1] inMode: NSDefaultRunLoopMode dequeue: YES]; if (e) [NSApp sendEvent: e];
        if (!ready && [limit timeIntervalSinceNow] < 18.5) { ready = YES; starts = ends = viewStarts = viewEnds = asked = during = outside = 0; printf("READY %s\n", [NSStringFromRect([w frame]) UTF8String]); fflush(stdout); }
        if (ready && during + outside != before) { before = during + outside; still = [NSDate date]; }
        if (still != nil && [still timeIntervalSinceNow] < -2) break;
    } }
    if (during + outside == 0) { printf("SKIP nobody resized the window\n"); return 77; }
    same("told once that it begins", [NSString stringWithFormat: @"%d", starts], @"1"); same("told once that it ends", [NSString stringWithFormat: @"%d", ends], @"1");
    same("the views too", [NSString stringWithFormat: @"%d and %d", viewStarts, viewEnds], @"1 and 1");
    same("inLiveResize while it goes on", during > 0 ? @"yes" : @"no", @"yes"); same("and not after it", [w inLiveResize] ? @"yes" : @"no", @"no");
    same("the delegate is asked about the size", asked > 0 ? @"yes" : @"no", @"yes");
    NSSize s = [[w contentView] frame].size; same("the content keeps two to one", fabs(s.width - 2 * s.height) <= 2 ? @"yes" : NSStringFromSize(s), @"yes");
} return end(); }

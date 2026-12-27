// guest test: a scroll view tells when the user begins to scroll, while they do and when it ends.
// Where the right answer comes from: NSScrollView documentation: NSScrollViewWillStartLiveScrollNotification "posted on the main thread at the beginning of user-initiated live scroll tracking", DidLiveScroll "after changing the clipView bounds origin due to a
// user-initiated event", DidEndLiveScroll "at the end of live scroll tracking". A wheel without phases may send DidLiveScroll alone, by the same page; so only a touchpad gesture asks for all three.
// NEEDS WINDOWS: a window object, never shown. Control check: the gesture scrolls the document.
#import <AppKit/AppKit.h>
#include <stdio.h>
#include <string.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSScrollView *scroll;
static void wheel(int64_t phase, int32_t dy) {
    CGEventRef e = CGEventCreateScrollWheelEvent(NULL, kCGScrollEventUnitPixel, 1, dy);
    CGEventSetIntegerValueField(e, kCGScrollWheelEventIsContinuous, 1); CGEventSetIntegerValueField(e, kCGScrollWheelEventScrollPhase, phase);
    [scroll scrollWheel: [NSEvent eventWithCGEvent: e]]; CFRelease(e);
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.02]];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 200, 200) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: YES];
    scroll = [[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 200, 200)]; [scroll setHasVerticalScroller: YES];
    [scroll setDocumentView: [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 180, 5000)]]; [[window contentView] addSubview: scroll]; [[scroll documentView] scrollPoint: NSMakePoint(0, 2500)];
    __block int began = 0, moved = 0, ended = 0; NSNotificationCenter *c = [NSNotificationCenter defaultCenter];
    [c addObserverForName: NSScrollViewWillStartLiveScrollNotification object: scroll queue: nil usingBlock: ^(NSNotification *n) { began++; }];
    [c addObserverForName: NSScrollViewDidLiveScrollNotification object: scroll queue: nil usingBlock: ^(NSNotification *n) { moved++; }];
    [c addObserverForName: NSScrollViewDidEndLiveScrollNotification object: scroll queue: nil usingBlock: ^(NSNotification *n) { ended++; }];
    CGFloat before = [[scroll contentView] bounds].origin.y;
    wheel(1, -10); for (int i = 0; i < 5; i++) wheel(2, -10); wheel(4, 0);
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 2]];
    same("control: the gesture scrolls", [[scroll contentView] bounds].origin.y != before ? @"yes" : @"no", @"yes");
    same("told once that it begins", [NSString stringWithFormat: @"%d", began], @"1");
    same("told while it moves", moved > 0 ? @"yes" : @"no", @"yes");
    same("told once that it ended", [NSString stringWithFormat: @"%d", ended], @"1");
} return end(); }

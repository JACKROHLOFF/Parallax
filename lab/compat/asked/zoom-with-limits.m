// Where does Zoom put a window whose size is limited, with and without a delegate that is asked for the standard frame, and when does it say that it is zoomed? Run as an app in front.
#import <Cocoa/Cocoa.h>
static void wait_(double s) { [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:s]]; }
@interface D : NSObject <NSWindowDelegate> @property int how; @property NSRect given; @end
@implementation D
- (NSRect)windowWillUseStandardFrame:(NSWindow *)w defaultFrame:(NSRect)f { self.given = f; if (self.how == 2) return NSMakeRect(50, 70, 350, 210); return f; }
@end
static NSString *r(NSRect f) { return [NSString stringWithFormat:@"%g %g %g x %g", f.origin.x, f.origin.y, f.size.width, f.size.height]; }
static void one(NSRect start, NSSize min, NSSize max, int how, unsigned style) {
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 100, 100) styleMask:style backing:2 defer:NO]; w.releasedWhenClosed = NO;
    D *d = [D new]; d.how = how; if (how) w.delegate = d;
    [w setFrame:start display:NO]; if (min.width) w.minSize = min; if (max.width) w.maxSize = max;
    [w makeKeyAndOrderFront:nil]; wait_(.15); BOOL z0 = w.zoomed; NSRect before = w.frame;
    [w zoom:nil]; wait_(.45); NSRect a = w.frame; BOOL z1 = w.zoomed; [w zoom:nil]; wait_(.45);
    printf("%s, style %u, least %g x %g, most %g x %g, %s: zoomed %d -> %s zoomed %d -> %s zoomed %d%s\n", r(before).UTF8String, style, min.width, min.height, max.width, max.height,
        how == 0 ? "no delegate" : how == 1 ? "delegate gives the frame back" : "delegate says 50 70 350 x 210", z0, r(a).UTF8String, z1, r(w.frame).UTF8String, w.zoomed, how ? [NSString stringWithFormat:@" (asked with %@)", r(d.given)].UTF8String : "");
    [w orderOut:nil];
}
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; [NSApp setActivationPolicy:0]; [NSApp finishLaunching]; [NSApp activateIgnoringOtherApps:YES]; wait_(.5);
    NSRect v = NSScreen.mainScreen.visibleFrame; printf("macOS %s\nvisible %s, screen %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String, r(v).UTF8String, r(NSScreen.mainScreen.frame).UTF8String);
    NSSize no = {0, 0}, most = {400, 260}; float W = v.size.width, H = v.size.height;
    for (int how = 0; how < 3; how++) {
        one(NSMakeRect(60, 80, 300, 200), no, no, how, 15); one(NSMakeRect(60, 80, 300, 200), no, most, how, 15); one(NSMakeRect(W - 320, H - 230, 300, 200), no, most, how, 15);
        one(NSMakeRect(60, 80, 300, 200), no, NSMakeSize(400, 10000), how, 15); one(NSMakeRect(60, 80, 300, 200), no, NSMakeSize(10000, 260), how, 15);
        one(NSMakeRect(W - 100, 80, 300, 200), no, most, how, 15); one(NSMakeRect(60, 10, 300, 200), no, most, how, 15); one(NSMakeRect(60, 80, 300, 200), no, no, how, 7);
        one(NSMakeRect(60, 80, 600, 500), NSMakeSize(500, 400), no, how, 15); one(NSMakeRect((W - 400) / 2, (H - 260) / 2, 400, 260), no, most, how, 15); }
} }

// What do the commands do that macOS adds to an application's menus: Zoom All, Minimize All, Close All, Arrange in Front, and Move & Resize on windows that can't be resized? ./window-commands: puts itself into a bundle and starts itself once for every command.
// Windows: A (the key window), B, F (can't be resized), S (at most 600 x 500, at least 400 x 300), N (no close and no minimize button), P (a panel), H (never shown), M (minimized). Said: their frames as distances from the four sides of the visible area, their state, and what their delegate was asked.
#import <Cocoa/Cocoa.h>

static NSMutableArray *windows, *asked;
@interface Asked : NSObject <NSWindowDelegate>
@end
@implementation Asked
- (BOOL)windowShouldClose:(NSWindow *)w { [asked addObject:[w.title stringByAppendingString:@" should close?"]]; return ![w.title isEqual:@"B"]; }
- (void)windowWillClose:(NSNotification *)n { [asked addObject:[[n.object title] stringByAppendingString:@" closes"]]; }
- (BOOL)windowShouldZoom:(NSWindow *)w toFrame:(NSRect)f { [asked addObject:[w.title stringByAppendingString:@" should zoom?"]]; return YES; }
- (NSRect)windowWillUseStandardFrame:(NSWindow *)w defaultFrame:(NSRect)f { if (![asked.lastObject isEqual:[w.title stringByAppendingString:@" which frame?"]]) [asked addObject:[w.title stringByAppendingString:@" which frame?"]]; return f; }
@end
static NSWindow *window(Class c, NSString *title, NSRect r, NSUInteger mask) {
    static Asked *d; if (!d) d = [Asked new];
    NSWindow *w = [[c alloc] initWithContentRect:r styleMask:NSWindowStyleMaskTitled | mask backing:NSBackingStoreBuffered defer:NO];
    w.title = title; w.releasedWhenClosed = NO; w.delegate = d; [windows addObject:w]; return w;
}
static void wait_(double s) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow:s]; NSEvent *e; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
static void state(const char *when) {
    NSRect v = NSScreen.mainScreen.visibleFrame; printf(" %s\n", when);
    for (NSWindow *w in windows) { NSRect f = w.frame; printf("  %s [left %g bottom %g right %g top %g]%s%s%s%s\n", w.title.UTF8String, f.origin.x - v.origin.x, f.origin.y - v.origin.y, NSMaxX(v) - NSMaxX(f), NSMaxY(v) - NSMaxY(f), w.isZoomed ? " zoomed" : "", w.isKeyWindow ? " key" : "", w.isVisible ? "" : " not shown", w.isMiniaturized ? " minimized" : ""); }
    NSMutableArray *order = [NSMutableArray array]; for (NSWindow *w in NSApp.orderedWindows) [order addObject:w.title];
    printf("  in front to back: %s\n  asked: %s\n", [order componentsJoinedByString:@" "].UTF8String, [asked componentsJoinedByString:@", "].UTF8String); fflush(stdout); [asked removeAllObjects];
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (!strstr(argv[0], ".app/")) {
            NSFileManager *f = NSFileManager.defaultManager; NSString *app = [NSTemporaryDirectory() stringByAppendingPathComponent:@"Commands.app"], *in = [app stringByAppendingPathComponent:@"Contents/MacOS"];
            [f createDirectoryAtPath:in withIntermediateDirectories:YES attributes:nil error:nil]; [f copyItemAtPath:NSBundle.mainBundle.executablePath ?: NSProcessInfo.processInfo.arguments[0] toPath:[in stringByAppendingPathComponent:@"Commands"] error:nil];
            [@{@"CFBundleExecutable" : @"Commands", @"CFBundleIdentifier" : @"org.example.commands", @"CFBundleName" : @"Commands", @"CFBundlePackageType" : @"APPL"} writeToFile:[app stringByAppendingPathComponent:@"Contents/Info.plist"] atomically:YES];
            for (NSString *how in @[ @"zoomAll:", @"zoomAll: when some are zoomed", @"miniaturizeAll:", @"closeAll:", @"arrangeInFront:", @"alternateArrangeInFront:", @"F _zoomFill:", @"F _zoomLeft:", @"F _zoomBottomRight:", @"F _zoomLeftAndRight:", @"S _zoomFill:", @"S _zoomLeft:", @"S _zoomTopRight:", @"S _zoomCenter:", @"P _zoomRight:", @"_zoomQuarters:", @"_zoomLeftThreeUp:", @"performMiniaturize:", @"N performMiniaturize:", @"N performClose:", @"F performZoom:" ]) {
                printf("== %s\n", how.UTF8String); fflush(stdout);
                NSString *said = [NSTemporaryDirectory() stringByAppendingPathComponent:@"commands-said.txt"]; [f removeItemAtPath:said error:nil];
                NSTask *t = [[NSTask alloc] init]; t.launchPath = @"/usr/bin/open"; t.arguments = @[ @"-n", @"-W", @"-a", app, @"--stdout", said, @"--args", how ]; [t launch]; [t waitUntilExit];
                printf("%s", [[NSString stringWithContentsOfFile:said encoding:NSUTF8StringEncoding error:nil] ?: @"(said nothing)\n" UTF8String]); fflush(stdout);
            }
            return 0;
        }
        NSString *how = @(argv[1]); windows = [NSMutableArray new]; asked = [NSMutableArray new];
        [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        dispatch_async(dispatch_get_main_queue(), ^{ @autoreleasepool {
            [NSApp activateIgnoringOtherApps:YES]; wait_(0.5);
            NSUInteger all = NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable, big = all | NSWindowStyleMaskResizable;
            NSWindow *m = window(NSWindow.class, @"M", NSMakeRect(100, 100, 300, 200), big), *h = window(NSWindow.class, @"H", NSMakeRect(120, 120, 310, 210), big);
            NSWindow *n = window(NSWindow.class, @"N", NSMakeRect(140, 160, 320, 220), NSWindowStyleMaskResizable), *p = window(NSPanel.class, @"P", NSMakeRect(900, 500, 330, 230), big);
            NSWindow *s = window(NSWindow.class, @"S", NSMakeRect(160, 180, 450, 340), big), *f = window(NSWindow.class, @"F", NSMakeRect(180, 200, 350, 250), all);
            s.contentMaxSize = NSMakeSize(600, 500); s.contentMinSize = NSMakeSize(400, 300);
            NSWindow *b = window(NSWindow.class, @"B", NSMakeRect(200, 220, 520, 380), big), *a = window(NSWindow.class, @"A", NSMakeRect(220, 240, 500, 400), big);
            [m orderFront:nil]; [m miniaturize:nil]; for (NSWindow *w in @[ n, p, s, f, b ]) [w orderFront:nil]; [a makeKeyAndOrderFront:nil]; wait_(1);
            NSArray *words = [how componentsSeparatedByString:@" "]; NSString *command = [words[0] hasSuffix:@":"] ? words[0] : words[1]; NSWindow *on = a;
            if (![words[0] hasSuffix:@":"]) { on = [words[0] isEqual:@"F"] ? f : [words[0] isEqual:@"S"] ? s : [words[0] isEqual:@"P"] ? p : n; [on makeKeyAndOrderFront:nil]; wait_(0.3); }
            if ([how hasSuffix:@"zoomed"]) { [b zoom:nil]; wait_(0.6); }
            state("before");
            SEL sel = NSSelectorFromString(command); id who = [on respondsToSelector:sel] ? on : NSApp;
            NSMenuItem *i = [[NSMenuItem alloc] initWithTitle:@"x" action:sel keyEquivalent:@""]; BOOL can = [who respondsToSelector:sel], valid = can && (![who respondsToSelector:@selector(validateMenuItem:)] || [who validateMenuItem:i]);
            printf(" %s answers it: %s\n", who == NSApp ? "the application" : "the window", !can ? "no" : valid ? "yes, on" : "yes, off");
            if (can) { [who performSelector:sel withObject:nil]; wait_(1); state("after"); }
            if ([how isEqual:@"zoomAll:"] || [how hasPrefix:@"miniaturizeAll:"]) { [who performSelector:sel withObject:nil]; wait_(1); state("a second time"); }
            exit(0);
        } });
        [NSApp run];
    }
    return 0;
}

// Where a window's title, toolbar items and buttons stand and how round its corners are: an ordinary window, one with a unified,
// compact, expanded and preference toolbar, and one with a sidebar of full height. Shows windows: run it in a macOS machine, in front.
// LEFT is a black window behind each, so that a picture of the screen tells the shape of the corners (SHOTS=1 waits 3 s for one).
//
// From the pictures (macOS 27.3, black-box observation): all of them, for programs of both ages, have the same corner, a circle of
// 16 points a little flattened at its ends, above and below. A window that gets a toolbar grows downwards: its upper edge stays.
// The title of a program built with SDK 26 or newer stands at the left (x 82 behind the buttons, 18 without buttons, 106 with a
// unified toolbar, 193 or 198 behind a sidebar of 180), in an older one in the middle, except with a unified toolbar (89).
#import <Cocoa/Cocoa.h>
#include <stdio.h>

@interface Bar : NSObject <NSToolbarDelegate>
@end
@implementation Bar
- (NSToolbarItem *) toolbar: (NSToolbar *) t itemForItemIdentifier: (NSString *) i willBeInsertedIntoToolbar: (BOOL) f {
    NSToolbarItem *item = [[[NSToolbarItem alloc] initWithItemIdentifier: i] autorelease];
    [item setLabel: @"Item"];
    [item setImage: [NSImage imageWithSystemSymbolName: @"star" accessibilityDescription: nil]];
    [item setTarget: self];
    [item setAction: @selector(go:)];
    return item;
}
- (void) go: (id) sender {}
- (NSArray *) toolbarDefaultItemIdentifiers: (NSToolbar *) t { return @[ @"a", @"b", NSToolbarFlexibleSpaceItemIdentifier, @"c" ]; }
- (NSArray *) toolbarAllowedItemIdentifiers: (NSToolbar *) t { return [self toolbarDefaultItemIdentifiers: t]; }
@end

static void walk(NSView *v, NSWindow *w, int depth) {
    for (NSView *s in [v subviews]) {
        NSRect r = [s convertRect: [s bounds] toView: nil];
        CGFloat top = NSHeight([w frame]) - NSMaxY(r);
        BOOL text = [s isKindOfClass: [NSTextField class]] && [[(NSTextField *) s stringValue] length] > 0, button = [s isKindOfClass: [NSButton class]];
        if ((text || button) && ![s isHiddenOrHasHiddenAncestor])
            printf("  %s \"%s\" x %g top %g size %g %g%s\n", text ? "text" : "button", text ? [[(NSTextField *) s stringValue] UTF8String] : "", NSMinX(r), top, NSWidth(r), NSHeight(r),
                   text ? [[NSString stringWithFormat: @" font %g weight %g alpha %.2f", [[(NSTextField *) s font] pointSize],
                                                       [[[[[(NSTextField *) s font] fontDescriptor] objectForKey: NSFontTraitsAttribute] objectForKey: NSFontWeightTrait] doubleValue], [s alphaValue]] UTF8String] : "");
        walk(s, w, depth + 1);
    }
}

static void spin(double s) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: s]]; }

int main(void) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular];
        [NSApp finishLaunching];
        [NSApp activateIgnoringOtherApps: YES];
        spin(1);
        NSWindow *black = [[NSWindow alloc] initWithContentRect: NSMakeRect(50, 100, 700, 560) styleMask: NSWindowStyleMaskBorderless backing: NSBackingStoreBuffered defer: NO];
        [black setBackgroundColor: [NSColor blackColor]];
        [black orderFront: nil];
        static const char *const names[] = {"ordinary", "titled only", "automatic toolbar", "expanded toolbar", "preference toolbar", "unified toolbar", "compact toolbar", "sidebar", "sidebar and unified toolbar", "utility panel", "subtitle"};
        for (int k = 0; k < 11; k++) {
            NSUInteger mask = k == 1 ? NSWindowStyleMaskTitled : NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable;
            if (k == 7 || k == 8) mask |= NSWindowStyleMaskFullSizeContentView;
            if (k == 9) mask |= NSWindowStyleMaskUtilityWindow;
            NSWindow *w = [[k == 9 ? [NSPanel class] : [NSWindow class] alloc] initWithContentRect: NSMakeRect(150, 200, 500, 300) styleMask: mask backing: NSBackingStoreBuffered defer: NO];
            [w setReleasedWhenClosed: NO];
            [w setTitle: @"Title"];
            if (k == 10) [w setSubtitle: @"Sub"];
            if ((k >= 2 && k <= 6) || k == 8) {
                NSToolbar *bar = [[NSToolbar alloc] initWithIdentifier: [NSString stringWithFormat: @"t%d", k]];
                [bar setDelegate: [[Bar alloc] init]];
                [w setToolbarStyle: k == 8 ? NSWindowToolbarStyleUnified : k - 2];
                [w setToolbar: bar];
            }
            if (k == 7 || k == 8) {
                NSSplitViewController *split = [[NSSplitViewController alloc] init];
                NSViewController *a = [[NSViewController alloc] init], *b = [[NSViewController alloc] init];
                [a setView: [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 180, 300)]];
                [b setView: [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 320, 300)]];
                [split addSplitViewItem: [NSSplitViewItem sidebarWithViewController: a]];
                [split addSplitViewItem: [NSSplitViewItem splitViewItemWithViewController: b]];
                [w setContentViewController: split];
                [w setContentSize: NSMakeSize(500, 300)];
                [w setFrameOrigin: NSMakePoint(150, 200)];
                [w makeKeyAndOrderFront: nil];
                spin(0.5);
                NSRect r = [[a view] convertRect: [[a view] bounds] toView: nil], q = [[b view] convertRect: [[b view] bounds] toView: nil];
                printf("%s: sidebar's view %g %g %g %g, the other's %g %g %g %g, safe area %g %g %g %g\n", names[k], r.origin.x, r.origin.y, r.size.width, r.size.height, q.origin.x, q.origin.y, q.size.width, q.size.height,
                       [[b view] safeAreaInsets].top, [[b view] safeAreaInsets].left, [[b view] safeAreaInsets].bottom, [[b view] safeAreaInsets].right);
            }
            [w makeKeyAndOrderFront: nil];
            spin(0.6);
            NSRect f = [w frame], l = [w contentLayoutRect];
            printf("%s: frame %g %g, layout rect %g %g %g %g, key %d\n", names[k], f.size.width, f.size.height, l.origin.x, l.origin.y, l.size.width, l.size.height, [w isKeyWindow]);
            walk([[w contentView] superview], w, 0);
            if (getenv("SHOTS")) { printf("shot %d\n", k); spin(3); }
            [w orderOut: nil];
            spin(0.2);
        }
        printf("done\n");
    }
    return 0;
}

// How much of a window is frame: title bars and toolbars by style mask, toolbar style, titles below and accessory views; and where the content, its safe area and the buttons then are.
// Run it as it is and stamped as built with the SDK of macOS 15 (compat/asked/older.py): half of all applications are. Darling has 22 points for every titled window.
#import <AppKit/AppKit.h>
#include <stdio.h>

static NSString *box(NSRect r) { return [NSString stringWithFormat: @"%g %g %g x %g", r.origin.x, r.origin.y, r.size.width, r.size.height]; }

@interface Items : NSObject <NSToolbarDelegate>
@end
@implementation Items
- (NSArray *) toolbarDefaultItemIdentifiers: (NSToolbar *) t { return @[ @"one", @"two" ]; }
- (NSArray *) toolbarAllowedItemIdentifiers: (NSToolbar *) t { return @[ @"one", @"two" ]; }
- (NSArray *) toolbarSelectableItemIdentifiers: (NSToolbar *) t { return @[ @"one", @"two" ]; }
- (NSToolbarItem *) toolbar: (NSToolbar *) t itemForItemIdentifier: (NSString *) name willBeInsertedIntoToolbar: (BOOL) flag {
    NSToolbarItem *item = [[NSToolbarItem alloc] initWithItemIdentifier: name];
    item.label = name;
    item.image = [NSImage imageNamed: NSImageNameAddTemplate];
    item.target = self;
    item.action = @selector(description);
    return item;
}
@end

static void tell(const char *what, NSWindow *w) {
    [w layoutIfNeeded];
    NSRect frame = w.frame, inner = [w contentRectForFrameRect: frame];
    NSView *close = [w standardWindowButton: NSWindowCloseButton];
    printf("%s: frame %g x %g, content %s, layout %s, view %s, safe %g %g %g %g, close %s, zoom %s\n", what, frame.size.width, frame.size.height,
           box(NSOffsetRect(inner, -frame.origin.x, -frame.origin.y)).UTF8String, box(w.contentLayoutRect).UTF8String, box(w.contentView.frame).UTF8String,
           w.contentView.safeAreaInsets.top, w.contentView.safeAreaInsets.left, w.contentView.safeAreaInsets.bottom, w.contentView.safeAreaInsets.right,
           close ? box([close convertRect: close.bounds toView: nil]).UTF8String : "none",
           [w standardWindowButton: NSWindowZoomButton] ? box([[w standardWindowButton: NSWindowZoomButton] convertRect: [w standardWindowButton: NSWindowZoomButton].bounds toView: nil]).UTF8String : "none");
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSRect r = NSMakeRect(100, 100, 400, 300);
        struct { const char *name; NSUInteger mask; } kinds[] = {
            { "borderless", 0 }, { "titled", 1 }, { "titled closable", 3 }, { "ordinary", 15 }, { "full size content", 15 | 1 << 15 }, { "utility", 15 | 1 << 4 },
            { "hud", 3 | 1 << 4 | 1 << 13 }, { "textured", 15 | 1 << 8 }, { "unified", 15 | 1 << 12 }, { "document modal", 1 | 1 << 6 }, { "nonactivating", 1 | 1 << 7 },
        };
        for (int i = 0; i < (int) (sizeof kinds / sizeof *kinds); i++) {
            for (int panel = 0; panel < 2; panel++) {
                Class class = panel ? [NSPanel class] : [NSWindow class];
                NSRect f = [class frameRectForContentRect: r styleMask: kinds[i].mask], c = [class contentRectForFrameRect: r styleMask: kinds[i].mask];
                printf("%s %s: frame for content %s, content for frame %s, least width for a title %g\n", kinds[i].name, panel ? "panel" : "window", box(f).UTF8String, box(c).UTF8String,
                       [class minFrameWidthWithTitle: @"A title" styleMask: kinds[i].mask]);
            }
            if (kinds[i].mask & (1 << 4 | 1 << 13 | 1 << 7)) continue; // for panels only
            NSWindow *w = [[NSWindow alloc] initWithContentRect: r styleMask: kinds[i].mask backing: NSBackingStoreBuffered defer: NO];
            w.releasedWhenClosed = NO;
            tell(kinds[i].name, w);
        }
        Items *items = [Items new];
        for (int full = 0; full < 2; full++)
            for (int style = 0; style < 5; style++)
                for (int mode = 1; mode < 4; mode++)
                    for (int hidden = 0; hidden < 2; hidden++) {
                        NSWindow *w = [[NSWindow alloc] initWithContentRect: r styleMask: 15 | (full ? 1 << 15 : 0) backing: NSBackingStoreBuffered defer: NO];
                        w.releasedWhenClosed = NO;
                        w.title = @"A title";
                        if (hidden) w.titleVisibility = NSWindowTitleHidden;
                        w.toolbarStyle = style;
                        NSToolbar *t = [[NSToolbar alloc] initWithIdentifier: [NSString stringWithFormat: @"t%d%d%d%d", full, style, mode, hidden]];
                        t.delegate = items;
                        t.displayMode = mode;
                        w.toolbar = t;
                        char name[120];
                        snprintf(name, sizeof name, "%stoolbar style %d, display %d%s", full ? "full size, " : "", style, mode, hidden ? ", no title" : "");
                        tell(name, w);
                        [w orderFront: nil];
                        [NSRunLoop.currentRunLoop runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.02]];
                        snprintf(name, sizeof name, "  shown");
                        tell(name, w);
                        [w close];
                    }
        NSWindow *w = [[NSWindow alloc] initWithContentRect: r styleMask: 15 backing: NSBackingStoreBuffered defer: NO];
        w.releasedWhenClosed = NO;
        w.subtitle = @"below";
        tell("with a subtitle", w);
        for (int where = 0; where < 3; where++) {
            NSTitlebarAccessoryViewController *a = [NSTitlebarAccessoryViewController new];
            a.view = [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 60, 24)];
            a.layoutAttribute = (NSLayoutAttribute[]) { NSLayoutAttributeBottom, NSLayoutAttributeLeft, NSLayoutAttributeRight }[where];
            [w addTitlebarAccessoryViewController: a];
            tell((const char *[]) { "with an accessory at the bottom", "and one at the left", "and one at the right" }[where], w);
            printf("  it is at %s\n", box([a.view convertRect: a.view.bounds toView: nil]).UTF8String);
        }
    }
    return 0;
}

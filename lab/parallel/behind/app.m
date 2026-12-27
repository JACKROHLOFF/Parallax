// A small app with three ways into something: two menu items and a button. BROKEN=1 takes all three away (the item is off, the button isn't there, the item is missing), as a fault of Darling's would.
#import <AppKit/AppKit.h>
@interface Delegate : NSObject <NSApplicationDelegate> { NSWindow *_window, *_import, *_options; NSTextField *_said; } @end
static BOOL broken;
static NSButton *button(NSString *title, id target, SEL action, CGFloat x) { NSButton *b = [NSButton buttonWithTitle: title target: target action: action]; b.frame = NSMakeRect(x, 14, 110, 32); return b; }
static NSWindow *window(NSString *title, CGFloat at) { NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(at, at, 380, 160) styleMask: 7 backing: NSBackingStoreBuffered defer: NO]; w.title = title; w.releasedWhenClosed = NO; return w; }
@implementation Delegate
- (void) applicationDidFinishLaunching: (NSNotification *) n {
    _window = window(@"Fruit", 200); _window.delegate = (id) self; if (!broken) [_window.contentView addSubview: button(@"Options", self, @selector(showOptions:), 20)]; [_window makeKeyAndOrderFront: nil];
}
- (void) importFruit: (id) sender { if (!_import) { _import = window(@"Import", 260); [_import.contentView addSubview: button(@"Count", self, @selector(count:), 20)]; _said = [[NSTextField labelWithString: @"nothing yet"] retain]; _said.frame = NSMakeRect(20, 80, 300, 20); [_import.contentView addSubview: _said]; } [_import makeKeyAndOrderFront: nil]; }
- (void) count: (id) sender { _said.stringValue = @"4 kinds of fruit"; }
- (void) showOptions: (id) sender { if (!_options) { _options = window(@"Options", 300); [_options.contentView addSubview: button(@"Copy", self, @selector(copyAll:), 20)]; } [_options makeKeyAndOrderFront: nil]; }
- (void) copyAll: (id) sender { [[NSPasteboard generalPasteboard] clearContents]; [[NSPasteboard generalPasteboard] setString: @"apples" forType: NSPasteboardTypeString]; }
- (void) about: (id) sender { [[NSPasteboard generalPasteboard] clearContents]; [[NSPasteboard generalPasteboard] setString: @"remembered" forType: NSPasteboardTypeString]; }
- (BOOL) validateMenuItem: (NSMenuItem *) i { return !(broken && i.action == @selector(importFruit:)); }
@end
int main(int argc, const char **argv) {
    @autoreleasepool {
        broken = getenv("BROKEN") != NULL; Delegate *d = [Delegate new]; [NSApplication sharedApplication].delegate = d; NSMenu *bar = [NSMenu new], *app = [NSMenu new], *file = [[NSMenu alloc] initWithTitle: @"File"];
        [[bar addItemWithTitle: @"Fruit" action: nil keyEquivalent: @""] setSubmenu: app]; [[bar addItemWithTitle: @"File" action: nil keyEquivalent: @""] setSubmenu: file];
        if (!broken) [app addItemWithTitle: @"Remember" action: @selector(about:) keyEquivalent: @""].target = d; [file addItemWithTitle: @"Import" action: @selector(importFruit:) keyEquivalent: @"i"].target = d; [NSApp setMainMenu: bar];
    }
    return NSApplicationMain(argc, argv);
}

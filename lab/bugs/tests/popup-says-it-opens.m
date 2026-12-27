// Does a pop-up button say that it is about to open? The menu is closed again at once. Needs a window.
// clang -fobjc-arc -framework AppKit popup-says-it-opens.m -o t && ./t
// Exit 0: NSPopUpButtonWillPopUpNotification came. 1: it didn't. 77 (SKIP): the menu's own delegate wasn't told either, so nothing opened.
#import <AppKit/AppKit.h>

@interface Menu : NSObject <NSMenuDelegate>
@property int opened;
@end
@implementation Menu
- (void)menuWillOpen:(NSMenu *)m { self.opened++; [NSRunLoop.currentRunLoop performInModes:@[NSEventTrackingRunLoopMode] block:^{ [m cancelTracking]; }]; }
@end

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication]; [NSApp finishLaunching];
        NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 240, 80) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        NSPopUpButton *b = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(20, 20, 200, 26) pullsDown:NO];
        [b addItemsWithTitles:@[@"one", @"two"]]; [w.contentView addSubview:b]; [w makeKeyAndOrderFront:nil];
        Menu *menu = [Menu new]; b.menu.delegate = menu;
        __block int told = 0;
        [NSNotificationCenter.defaultCenter addObserverForName:NSPopUpButtonWillPopUpNotification object:b queue:nil usingBlock:^(NSNotification *n) { told++; }];
        [b performClick:nil];
        if (!told && !menu.opened) { puts("SKIP nothing opened"); return 77; }
        printf("%s opened %d times, told %d times\n", told ? "ok" : "FAIL", menu.opened, told);
        return !told;
    }
}

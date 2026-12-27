// guest test: typing letters in an open pop-up menu goes to the item that begins with them; an item that is merely spelled with the letter somewhere is not the one meant; a list longer than the screen stays on the screen.
// Where the right answer comes from: Mac User Guide, keyboard shortcuts for menus ("Type the menu item's name" moves to it); a menu that doesn't fit shows an arrow at its end and scrolls (Human Interface Guidelines, Menus). Not recorded by us: one run on a Mac settles it.
// NEEDS WINDOWS: yes. The keys are posted to the application's own queue while the menu tracks; if the control check fails, the way of posting is at fault and the other lines mean nothing.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSPopUpButton *popup;
static NSWindow *window;
static void post(unichar k, unsigned short code) {
    NSString *s = [NSString stringWithCharacters: &k length: 1];
    [NSApp postEvent: [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: 0 timestamp: [[NSProcessInfo processInfo] systemUptime] windowNumber: [window windowNumber] context: nil
                                     characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: code] atStart: NO];
}
// Opens the menu on its first item, types, presses Return: the title that is chosen. Escape follows, for a menu that stays.
static NSString *typed(NSString *keys) {
    [popup selectItemAtIndex: 0];
    __block NSUInteger i = 0;
    NSTimer *t = [NSTimer timerWithTimeInterval: 0.15 repeats: YES block: ^(NSTimer *timer) {
        if (i < [keys length]) post([keys characterAtIndex: i], 0); else if (i == [keys length]) post('\r', 36); else if (i > [keys length] + 5) { [[popup menu] cancelTracking]; [timer invalidate]; }
        i++;
    }];
    [[NSRunLoop currentRunLoop] addTimer: t forMode: NSRunLoopCommonModes]; [[NSRunLoop currentRunLoop] addTimer: t forMode: NSEventTrackingRunLoopMode];
    [popup performClick: nil]; [t invalidate];
    while ([NSApp nextEventMatchingMask: NSEventMaskKeyDown untilDate: [NSDate dateWithTimeIntervalSinceNow: 0.1] inMode: NSDefaultRunLoopMode dequeue: YES]) ;
    return [popup titleOfSelectedItem];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching];
    window = [[NSWindow alloc] initWithContentRect: NSMakeRect(200, 300, 300, 100) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    popup = [[NSPopUpButton alloc] initWithFrame: NSMakeRect(20, 30, 200, 26) pullsDown: NO]; [[window contentView] addSubview: popup];
    [NSApp activateIgnoringOtherApps: YES]; [window makeKeyAndOrderFront: nil];
    [popup addItemsWithTitles: @[@"None", @"Old Slovak", @"Slovak", @"Swedish", @"serbian", @"Swahili"]];
    same("control: Down and Return choose the second item", typed([NSString stringWithFormat: @"%C", (unichar) NSDownArrowFunctionKey]), @"Old Slovak");
    same("s goes to an item that begins with it", [[typed(@"s") lowercaseString] hasPrefix: @"s"] ? @"yes" : @"no", @"yes");
    same("s, w goes to Swedish or Swahili, not to the second S", [@[@"Swedish", @"Swahili"] containsObject: typed(@"sw")] ? @"yes" : @"no", @"yes");
    same("s, w, a goes to Swahili", typed(@"swa"), @"Swahili");
    same("s, e goes to an item written small", typed(@"se"), @"serbian");
    [popup removeAllItems]; for (int i = 0; i < 300; i++) [popup addItemWithTitle: [NSString stringWithFormat: @"Item %03d", i]];
    [popup selectItemAtIndex: 150]; __block CGFloat tallest = 0;
    NSTimer *t = [NSTimer timerWithTimeInterval: 0.5 repeats: NO block: ^(NSTimer *timer) {
        NSArray *list = CFBridgingRelease(CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, kCGNullWindowID));
        for (NSDictionary *w in list) if ([w[(id) kCGWindowOwnerPID] intValue] == [[NSProcessInfo processInfo] processIdentifier]) tallest = MAX(tallest, [w[(id) kCGWindowBounds][@"Height"] doubleValue]);
        [[popup menu] cancelTracking];
    }];
    [[NSRunLoop currentRunLoop] addTimer: t forMode: NSEventTrackingRunLoopMode]; [[NSRunLoop currentRunLoop] addTimer: t forMode: NSRunLoopCommonModes];
    [popup performClick: nil];
    same("control: the long menu was seen", tallest > 150 ? @"yes" : @"no", @"yes");
    same("a menu of 300 items is no taller than the screen", tallest <= [[NSScreen mainScreen] frame].size.height ? @"yes" : @"no", @"yes");
} return end(); }

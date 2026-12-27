// Needs a window server. Build without ARC and run with a 15-second timeout.
#import <AppKit/AppKit.h>
#include <stdio.h>

@interface MenuRefresh : NSObject <NSMenuDelegate> {
@public
    NSUInteger notifications;
    NSUInteger openings;
    NSString *nextTitle;
    NSArray *titlesAtOpen;
}
@end

@implementation MenuRefresh
- (void)willPopUp:(NSNotification *)notification {
    NSPopUpButton *button = [notification object];
    notifications++;
    [button removeAllItems];
    [button addItemsWithTitles:@[@"Recent items", nextTitle]];
}

- (void)menuWillOpen:(NSMenu *)menu {
    openings++;
    NSMutableArray *titles = [NSMutableArray array];
    for (NSMenuItem *item in [menu itemArray])
        [titles addObject:[item title]];
    [titlesAtOpen release];
    titlesAtOpen = [titles copy];
}

- (void)dealloc {
    [titlesAtOpen release];
    [super dealloc];
}
@end

static BOOL openMenu(NSPopUpButton *button, NSWindow *window, MenuRefresh *refresh,
                     NSString *title) {
    refresh->nextTitle = title;
    NSUInteger previousNotifications = refresh->notifications;
    NSUInteger previousOpenings = refresh->openings;

    NSTimer *close = [NSTimer timerWithTimeInterval:0.15 repeats:NO block:^(NSTimer *timer) {
        (void)timer;
        NSEvent *escape = [NSEvent keyEventWithType:NSEventTypeKeyDown
                                          location:NSZeroPoint
                                     modifierFlags:0
                                         timestamp:[[NSProcessInfo processInfo] systemUptime]
                                      windowNumber:[window windowNumber]
                                           context:nil
                                        characters:@"\033"
                       charactersIgnoringModifiers:@"\033"
                                         isARepeat:NO
                                           keyCode:53];
        [NSApp postEvent:escape atStart:YES];
        [[button menu] cancelTracking];
    }];
    [[NSRunLoop currentRunLoop] addTimer:close forMode:NSEventTrackingRunLoopMode];
    [button performClick:nil];
    [close invalidate];

    BOOL passed = refresh->notifications == previousNotifications + 1
        && refresh->openings == previousOpenings + 1
        && [refresh->titlesAtOpen isEqual:@[@"Recent items", title]];
    printf("%s %s (notifications=%lu, openings=%lu, shown=%s)\n",
           passed ? "PASS" : "FAIL", [title UTF8String],
           (unsigned long)(refresh->notifications - previousNotifications),
           (unsigned long)(refresh->openings - previousOpenings),
           [[refresh->titlesAtOpen description] UTF8String] ?: "(none)");
    return passed;
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        [NSApp finishLaunching];
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 280, 100)
                                                       styleMask:NSWindowStyleMaskTitled
                                                         backing:NSBackingStoreBuffered
                                                           defer:NO];
        [window setReleasedWhenClosed:NO];
        NSPopUpButton *button = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(20, 30, 220, 26)
                                                         pullsDown:NO];
        [button addItemsWithTitles:@[@"Recent items", @"Stale item"]];
        [[window contentView] addSubview:button];
        [window makeKeyAndOrderFront:nil];

        MenuRefresh *refresh = [MenuRefresh new];
        [[button menu] setDelegate:refresh];
        NSNotificationCenter *center = [NSNotificationCenter defaultCenter];
        [center addObserver:refresh selector:@selector(willPopUp:)
                       name:NSPopUpButtonWillPopUpNotification object:button];

        [button selectItemAtIndex:0];
        BOOL quiet = refresh->notifications == 0;
        BOOL first = openMenu(button, window, refresh, @"First new item");
        BOOL second = openMenu(button, window, refresh, @"Second new item");

        [center removeObserver:refresh];
        [[button menu] setDelegate:nil];
        [window close];
        [refresh release];
        [button release];
        [window release];
        return !(quiet && first && second);
    }
}

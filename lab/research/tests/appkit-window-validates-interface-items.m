// Standalone AppKit regression: a window says itself which of its commands are on. A window class of an app's own that passes the question on with [super validateUserInterfaceItem:] gets an answer.
// Chrome's window class (NativeWidgetMacNSWindow, in every Electron app) does that for each command that it doesn't know; six recorded apps did (farm/reference/seam-*: keeweb, nethlink, sleek-app,
// kyokan-bob, jasper-app, parsify). The expected answers are what macOS 27.3.1 told these apps. Without the method the question ends in an exception ("unrecognized selector").
#import <AppKit/AppKit.h>
#include <stdio.h>

// macOS's own header says that NSWindow answers this (NSUserInterfaceValidations); Darling's doesn't
@interface NSWindow (Asked)
- (BOOL)validateUserInterfaceItem:(id<NSValidatedUserInterfaceItem>)item;
@end

@interface AsksAbove : NSWindow
@end

@implementation AsksAbove
- (BOOL)validateUserInterfaceItem:(id<NSValidatedUserInterfaceItem>)item
{
    return [super validateUserInterfaceItem:item];
}
@end

int main(void)
{
    @autoreleasepool {
        [NSApplication sharedApplication];
        const struct {
            const char *action;
            NSUInteger mask;
            int answer;
        } cases[] = {{"performClose:", 15, 1}, {"performMiniaturize:", 15, 1}, {"performZoom:", 15, 1}, {"makeKeyAndOrderFront:", 15, 1}, {"undo:", 15, 0}, {"redo:", 15, 0}};
        int failures = 0;
        for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
            NSWindow *window = [[AsksAbove alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:cases[i].mask backing:NSBackingStoreBuffered defer:NO];
            [window orderFront:nil];
            NSMenuItem *item = [[NSMenuItem alloc] initWithTitle:@"command" action:sel_registerName(cases[i].action) keyEquivalent:@""];
            int got;
            @try {
                got = [(id)window validateUserInterfaceItem:item];
            } @catch (NSException *e) {
                printf("FAIL %s: %s\n", cases[i].action, [[e reason] UTF8String]);
                failures++;
                continue;
            }
            if (got != cases[i].answer) {
                printf("FAIL %s with style mask %lu: %d, not %d\n", cases[i].action, (unsigned long)cases[i].mask, got, cases[i].answer);
                failures++;
            }
        }
        printf("window validates interface items failures=%d\n", failures);
        return failures != 0;
    }
}

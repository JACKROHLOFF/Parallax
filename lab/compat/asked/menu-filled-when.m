// clang -fobjc-arc -framework AppKit menu-filled-when.m -o menu-filled-when
// When does AppKit put its own commands (Fill, Center, Move & Resize) into the Window menu, if nobody opens it? They are there when the farm lists the menus of real apps, which only calls -update.
// Prints how many items the Window menu has after each step.
#import <AppKit/AppKit.h>
#include <stdio.h>

static NSMenu *windowMenu;

static void tell(const char *when)
{
    [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.5]];
    printf("%-60s %ld items, fill %s\n", when, (long)windowMenu.numberOfItems, [windowMenu itemWithTitle:@"Fill"] ? "yes" : "no");
}

int main(void)
{
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSApp.activationPolicy = NSApplicationActivationPolicyRegular;
        NSMenu *main = [[NSMenu alloc] initWithTitle:@"Main"], *app = [[NSMenu alloc] initWithTitle:@"App"];
        windowMenu = [[NSMenu alloc] initWithTitle:@"Window"];
        [main addItemWithTitle:@"App" action:NULL keyEquivalent:@""].submenu = app;
        [app addItemWithTitle:@"Quit" action:@selector(terminate:) keyEquivalent:@"q"];
        [main addItemWithTitle:@"Window" action:NULL keyEquivalent:@""].submenu = windowMenu;
        [windowMenu addItemWithTitle:@"Minimize" action:@selector(performMiniaturize:) keyEquivalent:@"m"];
        [windowMenu addItemWithTitle:@"Zoom" action:@selector(performZoom:) keyEquivalent:@""];
        NSApp.mainMenu = main;
        NSApp.windowsMenu = windowMenu;
        [NSApp finishLaunching];
        tell("after launching");
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:NO];
        window.title = @"One";
        [window makeKeyAndOrderFront:nil];
        [NSApp activateIgnoringOtherApps:YES];
        tell("with a window");
        [app update];
        tell("after -update of another menu");
        [main update];
        tell("after -update of the main menu");
        [windowMenu update];
        tell("after -update of the Window menu");
        NSEvent *key = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:NSEventModifierFlagCommand timestamp:0 windowNumber:window.windowNumber context:nil characters:@"9" charactersIgnoringModifiers:@"9" isARepeat:NO keyCode:25];
        [main performKeyEquivalent:key];
        tell("after a key equivalent that nothing has");
    }
    return 0;
}

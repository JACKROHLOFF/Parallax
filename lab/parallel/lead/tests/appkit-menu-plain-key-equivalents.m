// guest test: a menu command whose shortcut has no Command, Option or Control (F5 for Refresh, Space for Play, Delete) runs when the key is pressed, sent the way the system sends it: to the application, not to the menu.
// Where the right answer comes from: genuine macOS 27.3 answers that a menu takes a plain F5, with and without the function flag (compat/asked/function-key-equivalents.macos); recorded apps have such commands
// (textmate, freac, pinta, openaudible: F-keys; blankie, solvespace: Space). A text view that has the keyboard gets Space first, as everybody knows from typing. To be checked on a Mac: that Space reaches the menu from a view that doesn't take it.
// The existing tests ask -[NSMenu performKeyEquivalent:] or press Command, so they pass although no such key gets as far as the menu.
// NEEDS WINDOWS: yes (a key window). Control checks: Command-R, and the menu asked directly.
#import <AppKit/AppKit.h>
#include <stdio.h>
#include <string.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSMutableArray *ran;
@interface Taker : NSObject @end
@implementation Taker
- (void) take: (NSMenuItem *) item { [ran addObject: [item title]]; }
@end
@interface Idle : NSView @end
@implementation Idle
- (BOOL) acceptsFirstResponder { return YES; }
@end
static NSWindow *window;
static NSEvent *key(unichar k, NSUInteger flags, unsigned short code) {
    NSString *s = [NSString stringWithCharacters: &k length: 1];
    return [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: flags timestamp: [[NSProcessInfo processInfo] systemUptime] windowNumber: [window windowNumber] context: nil
                          characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: code];
}
// As the window system delivers it; an event that is only made with +keyEventWithType:... ignores Shift (appkit-menu-key-equivalent-shifted-characters.m)
static NSEvent *real(unsigned short code, NSUInteger flags) {
    CGEventRef cg = CGEventCreateKeyboardEvent(NULL, code, true); CGEventSetFlags(cg, (CGEventFlags) flags);
    NSEvent *e = [NSEvent eventWithCGEvent: cg]; CFRelease(cg); return e;
}
static NSString *sent(NSEvent *e) { [ran removeAllObjects]; [NSApp sendEvent: e]; return [ran count] ? [ran componentsJoinedByString: @"+"] : @"nothing"; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; ran = [NSMutableArray new]; Taker *taker = [Taker new];
    NSMenu *bar = [[NSMenu alloc] initWithTitle: @""], *menu = [[NSMenu alloc] initWithTitle: @"Go"]; NSMenuItem *top = [bar addItemWithTitle: @"Go" action: NULL keyEquivalent: @""]; [top setSubmenu: menu];
    struct { NSString *title; unichar k; NSUInteger flags; } items[] = { { @"Reload", 'r', NSEventModifierFlagCommand }, { @"Refresh", NSF5FunctionKey, 0 }, { @"Back", NSF5FunctionKey, NSEventModifierFlagShift }, { @"Play", ' ', 0 }, { @"Remove", 0x8, 0 } };
    for (int i = 0; i < 5; i++) { NSMenuItem *x = [menu addItemWithTitle: items[i].title action: @selector(take:) keyEquivalent: [NSString stringWithCharacters: &items[i].k length: 1]]; [x setTarget: taker]; [x setKeyEquivalentModifierMask: items[i].flags]; }
    [NSApp setMainMenu: bar];
    window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 300, 200) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    Idle *idle = [[Idle alloc] initWithFrame: NSMakeRect(0, 0, 300, 100)]; NSTextView *text = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 100, 300, 100)]; [[window contentView] addSubview: idle]; [[window contentView] addSubview: text];
    [NSApp finishLaunching]; [NSApp activateIgnoringOtherApps: YES]; [window makeKeyAndOrderFront: nil]; [window makeFirstResponder: idle];
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.5]];
    const NSUInteger fn = NSEventModifierFlagFunction;
    same("control: Command-R", sent(key('r', NSEventModifierFlagCommand, 15)), @"Reload");
    [ran removeAllObjects]; [bar performKeyEquivalent: key(NSF5FunctionKey, fn, 96)]; same("control: the menu itself takes F5", [ran componentsJoinedByString: @"+"], @"Refresh");
    same("F5", sent(key(NSF5FunctionKey, fn, 96)), @"Refresh");
    same("F5 from the keyboard", sent(real(96, fn)), @"Refresh");
    same("Shift-F5 from the keyboard", sent(real(96, fn | NSEventModifierFlagShift)), @"Back");
    same("Space in a view that doesn't take it", sent(key(' ', 0, 49)), @"Play");
    same("Delete from the keyboard, in a view that doesn't take it", sent(real(51, 0)), @"Remove"); // the item's key is U+0008, the event's U+007F (macOS 27.3.1)
    same("a hand-made Delete is compared as it is", sent(key(0x7F, 0, 51)), @"nothing");
    [window makeFirstResponder: text]; [text setString: @"a"]; [text setSelectedRange: NSMakeRange(1, 0)];
    same("Space in a text runs no command", sent(key(' ', 0, 49)), @"nothing"); same("it types", [text string], @"a ");
    same("F5 works from a text too", sent(key(NSF5FunctionKey, fn, 96)), @"Refresh");
} return end(); }

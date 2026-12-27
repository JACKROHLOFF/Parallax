// Before a key of the keyboard is looked for in a menu, every menu whose delegate has -menuNeedsUpdate: and no
// -menuHasKeyEquivalent:forEvent:target:action: is brought up to date, also those after the one that takes the key: a command that just became
// possible runs at once, one that has a new key answers to the new one. An event made with +keyEventWithType: updates nothing.
// Expected values observed on macOS 27.3.1 (26C91): "update bar, update File, update Edit, File command" for an event made with
// CGEventCreateKeyboardEvent, nothing for a hand-made one; an item that is off runs nothing.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int failures; static NSMutableArray *heard;
static void same(const char *what, id got, id want) { BOOL y = got == want || [got isEqual: want]; if (!y) failures++; printf("%s %s", y ? "ok" : "FAIL", what); if (!y) printf(": %s, expected %s", [[got description] UTF8String], [[want description] UTF8String]); printf("\n"); }
@interface Filler : NSObject <NSMenuDelegate> { @public BOOL ready; NSString *key; } @end
@implementation Filler
- (void) menuNeedsUpdate: (NSMenu *) m { [heard addObject: [@"update " stringByAppendingString: [m title]]]; if ([[m title] isEqual: @"bar"]) return; NSMenuItem *i = [m itemAtIndex: 0]; [i setEnabled: ready]; if (key) [i setKeyEquivalent: key]; }
- (void) act: (NSMenuItem *) i { [heard addObject: [i title]]; }
@end
static NSArray *press(NSMenu *m, CGKeyCode code, NSString *byHand) {
    [heard removeAllObjects]; NSEvent *e;
    if (byHand) e = [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: NSEventModifierFlagCommand timestamp: 1 windowNumber: 0 context: nil characters: byHand charactersIgnoringModifiers: byHand isARepeat: NO keyCode: code];
    else { CGEventRef c = CGEventCreateKeyboardEvent(NULL, code, true); CGEventSetFlags(c, kCGEventFlagMaskCommand); e = [NSEvent eventWithCGEvent: c]; CFRelease(c); }
    [m performKeyEquivalent: e]; return [[heard copy] autorelease];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; heard = [NSMutableArray new]; Filler *f = [Filler new]; NSMenu *bar = [[NSMenu alloc] initWithTitle: @"bar"]; [bar setDelegate: f];
    for (NSString *name in @[ @"File", @"Edit" ]) {
        NSMenu *m = [[NSMenu alloc] initWithTitle: name]; [m setAutoenablesItems: NO]; NSMenuItem *i = [m addItemWithTitle: [name stringByAppendingString: @" command"] action: @selector(act:) keyEquivalent: [name isEqual: @"File"] ? @"s" : @"c"];
        [i setTarget: f]; [i setEnabled: NO]; [m setDelegate: f]; [[bar addItemWithTitle: name action: NULL keyEquivalent: @""] setSubmenu: m];
    }
    NSArray *all = @[ @"update bar", @"update File", @"update Edit" ]; f->ready = YES; // key codes: 1 is S, 8 is C, 45 is N
    same("an event made by hand updates nothing", press(bar, 1, @"s"), @[]);
    same("a command that has become possible runs, after all menus were filled", press(bar, 1, nil), [all arrayByAddingObject: @"File command"]);
    same("one in the second menu too", press(bar, 8, nil), [all arrayByAddingObject: @"Edit command"]);
    f->ready = NO; same("one that has become impossible doesn't", press(bar, 1, nil), all);
    f->ready = YES; f->key = @"n"; same("a new key works at once", press(bar, 45, nil), [all arrayByAddingObject: @"File command"]);
    printf("%d failures\n", failures);
} return failures != 0; }

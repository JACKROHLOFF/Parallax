// guest test: a text that can be selected but not edited (a licence, a log, help, a label that can be copied) still answers to the keys that move, select and scroll, and hands on Escape.
// Where the right answer comes from: Apple's Text Editing guide: key events go through interpretKeyEvents: to commands, and NSTextView documents selection for selectable views, editable or not. Seen in everyday use of
// macOS (Page Down in a licence, Shift-arrow in Console); not recorded by us: run this file on a Mac once before relying on it.
// NEEDS WINDOWS: no. Control checks: the same keys in an editable view; typing changes nothing in the read-only one.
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

@interface Chain : NSResponder { @public NSMutableArray *got; }
@end
@implementation Chain
- (void) cancelOperation: (id) s { [got addObject: @"cancelOperation:"]; }
@end
@interface Heard : NSObject <NSTextViewDelegate> { @public NSMutableArray *got; }
@end
@implementation Heard
- (BOOL) textView: (NSTextView *) v doCommandBySelector: (SEL) c { [got addObject: NSStringFromSelector(c)]; return NO; }
@end
static void press(NSTextView *view, unichar key, NSUInteger flags) {
    NSString *s = [NSString stringWithCharacters: &key length: 1];
    if (key >= 0xF700) flags |= NSEventModifierFlagFunction | (key <= 0xF703 ? NSEventModifierFlagNumericPad : 0);
    [view keyDown: [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: flags timestamp: 0 windowNumber: 0 context: nil characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: 0]];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    for (int editable = 1; editable >= 0; editable--) {
        NSTextView *view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 300)]; Heard *heard = [Heard new]; heard->got = [NSMutableArray new];
        Chain *chain = [Chain new]; chain->got = [NSMutableArray new]; [view setNextResponder: chain];
        [view setString: @"one two three"]; [view setEditable: editable]; [view setSelectable: YES]; [view setDelegate: heard]; [view setSelectedRange: NSMakeRange(4, 0)];
        press(view, NSRightArrowFunctionKey, NSEventModifierFlagShift);
        same(editable ? "control: Shift-Right selects in an editable text" : "Shift-Right selects in a read-only text", NSStringFromRange([view selectedRange]), @"{4, 1}");
        [heard->got removeAllObjects]; press(view, NSPageDownFunctionKey, 0);
        same(editable ? "control: Page Down is a command" : "Page Down is a command in a read-only text", [heard->got componentsJoinedByString: @","], @"scrollPageDown:");
        press(view, 0x1B, 0);
        same(editable ? "control: Escape goes on to the next responder" : "Escape goes on from a read-only text", [chain->got count] ? @"yes" : @"no", @"yes");
        if (!editable) { press(view, 'x', 0); same("control: typing changes nothing in a read-only text", [view string], @"one two three"); }
    }
} return end(); }

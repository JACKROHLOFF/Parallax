// guest test: Delete, Forward Delete and the arrow keys take a character as a person sees it (an emoji, a letter with its accent), never half of one.
// Where the right answer comes from: Apple's String Programming Guide, "Characters and Grapheme Clusters": to move the insertion point or delete, work with rangeOfComposedCharacterSequenceAtIndex:, because
// half of a surrogate pair is no text (it can't be written as UTF-8). Half a character was never seen in a text view of macOS. Deleting letter and accent apart is only what deleteBackwardByDecomposingPreviousCharacter: does.
// NEEDS WINDOWS: no. Control checks: plain letters.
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

static NSTextView *view;
static NSString *after(NSString *text, NSUInteger caret, SEL command) {
    [view setString: text]; [view setSelectedRange: NSMakeRange(caret, 0)];
    [view performSelector: command withObject: nil];
    // A lone half can't be printed: say so.
    NSString *s = [view string]; NSRange r = [view selectedRange];
    return [s canBeConvertedToEncoding: NSUTF8StringEncoding] ? [NSString stringWithFormat: @"%@ %lu+%lu", s, (unsigned long) r.location, (unsigned long) r.length] : @"half a character left behind";
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 300)];
    NSString *emoji = @"a\U0001F600b", *accent = @"xe\u0301y";  // 😀 is two units long, e + accent as well
    same("control: delete a letter", after(@"abc", 2, @selector(deleteBackward:)), @"ac 1+0");
    same("control: forward delete a letter", after(@"abc", 1, @selector(deleteForward:)), @"ac 1+0");
    same("control: move over a letter", after(@"abc", 1, @selector(moveForward:)), @"abc 2+0");
    same("delete an emoji", after(emoji, 3, @selector(deleteBackward:)), @"ab 1+0");
    same("forward delete an emoji", after(emoji, 1, @selector(deleteForward:)), @"ab 1+0");
    same("right arrow over an emoji", after(emoji, 1, @selector(moveRight:)), ([NSString stringWithFormat: @"%@ 3+0", emoji]));
    same("left arrow over an emoji", after(emoji, 3, @selector(moveLeft:)), ([NSString stringWithFormat: @"%@ 1+0", emoji]));
    same("shift right selects the whole emoji", after(emoji, 1, @selector(moveRightAndModifySelection:)), ([NSString stringWithFormat: @"%@ 1+2", emoji]));
    same("shift left selects the whole emoji", after(emoji, 3, @selector(moveLeftAndModifySelection:)), ([NSString stringWithFormat: @"%@ 1+2", emoji]));
    same("right arrow over a letter with an accent", after(accent, 1, @selector(moveRight:)), ([NSString stringWithFormat: @"%@ 3+0", accent]));
    same("forward delete a letter with an accent", after(accent, 1, @selector(deleteForward:)), @"xy 1+0");
} return end(); }

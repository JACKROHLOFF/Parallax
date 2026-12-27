// guest test: Undo after a word that an input method composed (Chinese, Japanese, Korean, dead keys) gives the text as it was before the word, without leftovers of the composition.
// Where the right answer comes from: marked text is provisional ("a temporary range of characters", NSTextInputClient) and undo restores the text before the edit (NSTextView.allowsUndo).
// The exact number of undo steps wasn't seen on a Mac: the test only asks for the first state in the end.
// NEEDS WINDOWS: no (the view gets an undo manager from its delegate). Control check: undo of ordinary inserted text.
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

@interface Keeper : NSObject <NSTextViewDelegate> { @public NSUndoManager *undo; }
@end
@implementation Keeper
- (NSUndoManager *) undoManagerForTextView: (NSTextView *) v { return undo; }
@end
static NSTextView *view; static Keeper *keeper;
static void begin(NSString *text, NSRange selection) {
    [keeper->undo removeAllActions]; [view setString: text]; [keeper->undo removeAllActions]; [view breakUndoCoalescing]; [view setSelectedRange: selection];
}
static NSString *undone(void) {
    for (int i = 0; i < 10; i++) { while ([keeper->undo groupingLevel] > 0) [keeper->undo endUndoGrouping]; if (![keeper->undo canUndo]) break; [keeper->undo undo]; }
    return [view string];
}
static void mark(NSString *s) { [view setMarkedText: s selectedRange: NSMakeRange([s length], 0) replacementRange: NSMakeRange(NSNotFound, 0)]; }
static const NSRange nowhere = { NSNotFound, 0 };
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 300)]; keeper = [Keeper new]; keeper->undo = [NSUndoManager new];
    [view setAllowsUndo: YES]; [view setDelegate: keeper];
    begin(@"ab", NSMakeRange(1, 0)); [view insertText: @"X" replacementRange: nowhere];
    same("control: inserted text", [view string], @"aXb"); same("control: undone", undone(), @"ab");
    begin(@"ab", NSMakeRange(1, 0)); mark(@"n"); mark(@"ni"); [view insertText: @"\u4F60" replacementRange: nowhere];
    same("a composed word", [view string], @"a\u4F60b"); same("undo takes the word and its composition away", undone(), @"ab");
    begin(@"a old b", NSMakeRange(2, 3)); mark(@"ni"); [view insertText: @"\u4F60" replacementRange: nowhere];
    same("undo brings back the selection that the composition replaced", undone(), @"a old b");
    begin(@"", NSMakeRange(0, 0)); [view insertText: @"abc" replacementRange: nowhere]; [view setSelectedRange: NSMakeRange(0, 0)]; mark(@"x"); [view unmarkText];
    same("a composition ended by a click stays", [view string], @"xabc"); same("undo after it doesn't cut other text", undone(), @"");
} return end(); }

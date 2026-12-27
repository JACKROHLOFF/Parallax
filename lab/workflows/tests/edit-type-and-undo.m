// edit-type-and-undo.m: a person types, makes mistakes and takes them back. Judged is the text that is left, never whether a call succeeded. Keys go through the window as real key events, Undo through the menu's action.
//   clang -o t edit-type-and-undo.m -framework Cocoa && ./t
#include "person.h"
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES];
#define IS(what, want) is(what, [t string], want)
  [d begin: @""]; [d type: @"Hello world"]; IS("typing", @"Hello world");
  [d menu: @selector(undo:)]; expect([[t string] length] < 11, "undo takes something away", "still %s", [[t string] UTF8String]); [d menu: @selector(redo:)]; IS("redo brings it back", @"Hello world");
  [d begin: @"The first line.\nThe second line.\n"]; [t setSelectedRange: NSMakeRange(4, 0)]; [d type: @"very "]; IS("typing in the middle", @"The very first line.\nThe second line.\n"); [d undoAll]; IS("undone, the text that was there is all there", @"The first line.\nThe second line.\n"); [d redoAll]; IS("and redone", @"The very first line.\nThe second line.\n");
  [d begin: @"one two three"]; [t setSelectedRange: NSMakeRange(4, 3)]; [d type: @"2"]; IS("typing over a selection", @"one 2 three"); [d undoAll]; IS("undone, the selection's words are back", @"one two three");
  [d begin: @"one two three"]; [t setSelectedRange: NSMakeRange(8, 0)]; [d key: 51 text: @"\x7f" with: 0]; [d key: 51 text: @"\x7f" with: 0]; [d key: 51 text: @"\x7f" with: 0]; IS("three times backspace", @"one tthree"); [d undoAll]; IS("undone", @"one two three");
  [d begin: @"abc"]; [t setSelectedRange: NSMakeRange(3, 0)]; [d type: @"d"]; [t setSelectedRange: NSMakeRange(0, 0)]; [d type: @"X"]; IS("two places", @"Xabcd"); [d menu: @selector(undo:)]; IS("the last place first", @"abcd"); [d menu: @selector(undo:)]; IS("then the first", @"abc"); [d menu: @selector(redo:)]; [d menu: @selector(redo:)]; IS("both again", @"Xabcd");
  [d begin: @"keep this"]; [t setSelectedRange: NSMakeRange(5, 4)]; [d menu: @selector(cut:)]; IS("cut", @"keep "); [d menu: @selector(paste:)]; [d menu: @selector(paste:)]; IS("pasted twice", @"keep thisthis"); [d undoAll]; IS("cut and paste undone", @"keep this");
  [d begin: @"a\nb"]; [t setSelectedRange: NSMakeRange(1, 0)]; [d key: 36 text: @"\r" with: 0]; [d type: @"new"]; IS("return and a word", @"a\nnew\nb"); [d undoAll]; IS("undone too", @"a\nb");
  [d begin: @"start"]; [t selectAll: nil]; [d type: @"x"]; [d menu: @selector(undo:)]; IS("everything replaced by a slip, taken back", @"start"); is("and selected again", NSStringFromRange([t selectedRange]), @"{0, 5}");
  // a word made by an input method, which only the program that has the text can stand in for: marked text, one step an event, then the word
#define MARK(s) [t setMarkedText: s selectedRange: NSMakeRange([s length], 0) replacementRange: NSMakeRange(NSNotFound, 0)]; [d rest]
  [d begin: @"ab"]; [t setSelectedRange: NSMakeRange(1, 0)]; MARK(@"n"); MARK(@"ni"); [t insertText: @"\u4F60" replacementRange: NSMakeRange(NSNotFound, 0)]; [d rest]; IS("a composed word", @"a\u4F60b"); [d undoAll]; IS("undone with nothing of the composition left", @"ab");
  [d begin: @"a old b"]; [t setSelectedRange: NSMakeRange(2, 3)]; MARK(@"ni"); [t insertText: @"\u4F60" replacementRange: NSMakeRange(NSNotFound, 0)]; [d rest]; [d undoAll]; IS("a composition over a selection undone", @"a old b");
} return finish(); }

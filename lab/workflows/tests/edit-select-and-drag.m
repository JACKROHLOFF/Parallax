// edit-select-and-drag.m: a person selects with the mouse and the keyboard and moves words by dragging. Judged is what is selected and what the text says in the end.
//   clang -o t edit-select-and-drag.m -framework Cocoa && ./t
#include "person.h"
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; NSString *(^sel)(void) = ^{ return [[t string] substringWithRange: [t selectedRange]]; };
  [d begin: @"alpha beta gamma\ndelta epsilon\nzeta"];
  [d drag: [d placeOf: 6] to: [d placeOf: 11]]; is("dragging over a word", sel(), @"beta ");
  [d drag: [d placeOf: 11] to: [d placeOf: 6]]; is("and backwards", sel(), @"beta ");
  NSPoint p = [d placeOf: 8]; [d mouse: NSLeftMouseDown at: p clicks: 1 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 1 with: 0]; [d mouse: NSLeftMouseDown at: p clicks: 2 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 2 with: 0]; [d rest]; is("a double click takes the word", sel(), @"beta");
  [d mouse: NSLeftMouseDown at: p clicks: 3 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 3 with: 0]; [d rest]; is("a triple click takes the paragraph", sel(), @"alpha beta gamma\n");
  p = [d placeOf: 2]; [d mouse: NSLeftMouseDown at: p clicks: 1 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 1 with: 0]; p = [d placeOf: 20]; [d mouse: NSLeftMouseDown at: p clicks: 1 with: NSShiftKeyMask]; [d mouse: NSLeftMouseUp at: p clicks: 1 with: NSShiftKeyMask]; [d rest]; is("Shift-click selects as far as there", sel(), @"pha beta gamma\ndel");
  NSString *right = @"\uF703", *left = @"\uF702", *down = @"\uF701"; NSUInteger fn = NSFunctionKeyMask | NSNumericPadKeyMask;
  [t setSelectedRange: NSMakeRange(6, 0)]; [d key: 124 text: right with: fn | NSShiftKeyMask | NSAlternateKeyMask]; is("Shift-Option-Right takes a word", sel(), @"beta"); [d key: 124 text: right with: fn | NSShiftKeyMask | NSCommandKeyMask]; is("Shift-Command-Right the rest of the line", sel(), @"beta gamma");
  [t setSelectedRange: NSMakeRange(6, 0)]; [d key: 125 text: down with: fn]; [d key: 123 text: left with: fn | NSCommandKeyMask]; [d type: @"* "]; is("down, to the line's beginning, type", [t string], @"alpha beta gamma\n* delta epsilon\nzeta");
  [d begin: @"alpha beta gamma"]; [t setSelectedRange: NSMakeRange(6, 5)]; [d drag: [d placeOf: 8] to: [d placeOf: 0]]; is("a selected word dragged to the front", [t string], @"beta alpha gamma"); [d undoAll]; is("and taken back", [t string], @"alpha beta gamma");
  [t setSelectedRange: NSMakeRange(0, 0)]; [d menu: @selector(selectAll:)]; is("select all", sel(), @"alpha beta gamma"); [d menu: @selector(copy:)]; [d type: @"new"]; [d menu: @selector(paste:)]; is("typed over all and pasted behind", [t string], @"newalpha beta gamma");
} return finish(); }

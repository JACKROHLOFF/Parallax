// undo-after-forgetting.m: a program forgets the steps that can be undone, as many do after opening or saving; what is typed on from there can be undone again, and what was typed before can't.
//   clang -o t undo-after-forgetting.m -framework Cocoa && ./t
#include "person.h"
int main(void) { @autoreleasepool { Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; [d->window makeFirstResponder: t]; [d begin: @""]; @autoreleasepool { [d type: @"before"]; [d rest]; } // (a pool for each event, as the running app has)
  expect([d->undo canUndo], "typing can be undone", "not"); [d->undo removeAllActions]; expect(![d->undo canUndo], "forgotten", "still"); [d type: @" after"]; is("typed on", [t string], @"before after");
  expect([d->undo canUndo], "what is typed on can be undone", "Undo is grey"); if ([d->undo canUndo]) [d menu: @selector(undo:)]; is("and only that", [t string], @"before"); if ([d->undo canRedo]) [d menu: @selector(redo:)]; is("and done again", [t string], @"before after");
  // as many steps as the program keeps
  [d->undo removeAllActions]; [d->undo setLevelsOfUndo: 1]; [t breakUndoCoalescing]; [t setSelectedRange: NSMakeRange([[t string] length], 0)]; @autoreleasepool { [d type: @"!"]; [d rest]; } [t setSelectedRange: NSMakeRange(0, 0)]; @autoreleasepool { [d type: @"x"]; [d rest]; } if ([d->undo canUndo]) [d menu: @selector(undo:)]; is("with one step kept, one goes back", [t string], @"before after!"); expect(![d->undo canUndo], "and no more", "more");
} return finish(); }

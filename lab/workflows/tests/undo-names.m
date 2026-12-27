// undo-names.m: each step keeps its own name: after the last one is undone the menu offers the one before, and Redo names what was undone.
//   clang -o t undo-names.m -framework Foundation && ./t
#include "check.h"
static void is(const char *name, NSString *got, NSString *want) { expect(got == want || [got isEqual: want], name, "got \"%s\", expected \"%s\"", [got UTF8String] ?: "nil", [want UTF8String] ?: "nil"); }
@interface Thing : NSObject { @public NSString *state; NSUndoManager *undo; } @end
@implementation Thing
- (void) become: (NSString *) s { [undo registerUndoWithTarget: self selector: @selector(become:) object: state]; state = [s retain]; }
- (void) step: (NSString *) s named: (NSString *) n { [self become: s]; if (n) [undo setActionName: n]; waitFor(0.02, ^BOOL { return NO; }); }
@end
// (the joined source has this right already: Duet 1's fix-foundation/06)
int main(void) { @autoreleasepool { Thing *t = [Thing new]; NSUndoManager *u = t->undo = [NSUndoManager new]; t->state = @"";
  is("nothing to undo has no name", [u undoActionName] ?: @"", @""); [t step: @"a" named: @"Typing"]; [t step: @"b" named: @"Bold"];
  is("the last step", [u undoMenuItemTitle], @"Undo Bold"); [u undo]; is("its undo", t->state, @"a"); is("then the one before", [u undoMenuItemTitle], @"Undo Typing"); is("and Redo names what was undone", [u redoMenuItemTitle], @"Redo Bold");
  [u undo]; is("nothing left", [u undoActionName] ?: @"", @""); is("Redo the first", [u redoMenuItemTitle], @"Redo Typing"); [u redo]; is("Undo again names it", [u undoMenuItemTitle], @"Undo Typing"); is("Redo the second", [u redoMenuItemTitle], @"Redo Bold"); [u redo]; is("both are back", t->state, @"b"); is("with their names", [u undoMenuItemTitle], @"Undo Bold");
  [t step: @"c" named: nil]; is("a step without a name has none", [u undoMenuItemTitle], @"Undo");
  [u beginUndoGrouping]; [t become: @"d"]; [u beginUndoGrouping]; [t become: @"e"]; [u setActionName: @"Paste"]; [u endUndoGrouping]; [u endUndoGrouping]; waitFor(0.02, ^BOOL { return NO; }); is("named inside an inner group", [u undoMenuItemTitle], @"Undo Paste");
  [u undo]; is("and one step", t->state, @"c"); [u removeAllActions]; is("forgotten", [u undoActionName] ?: @"", @"");
} return finish(); }

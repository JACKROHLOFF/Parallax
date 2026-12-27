// document-knows-its-changes.m: a step that can be undone changes the document, or closing it would throw the work away without a question; each event is one step; and a field with a binding that commits what was typed leaves no group of steps open.
//   clang -o t document-knows-its-changes.m -framework Cocoa && ./t
#include "person.h"
@interface Note : NSDocument { @public NSString *words; } @property(copy) NSString *words; @end
@implementation Note @synthesize words;
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { return [words dataUsingEncoding: NSUTF8StringEncoding]; } - (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { return YES; }
- (void) change: (NSString *) s { [[self undoManager] registerUndoWithTarget: self selector: @selector(change:) object: words]; self.words = s; }
@end
static void event(void) { waitFor(0.05, ^BOOL { return NO; }); }
int main(void) { @autoreleasepool { Desk *d = [Desk desk]; Note *n = [Note new]; NSUndoManager *u = [n undoManager]; expect([u groupingLevel] == 0, "a new document has no step open", "%ld", (long)[u groupingLevel]); expect(![n isDocumentEdited], "and isn't changed", "changed"); event();
  n.words = @""; [n change: @"one"]; event(); expect([n isDocumentEdited], "a step changes it", "it doesn't know"); expect([u groupingLevel] == 0, "the step is closed with its event", "%ld open", (long)[u groupingLevel]); [n change: @"two"]; event();
  [u undo]; event(); is("Undo takes one step back", n.words, @"one"); expect([n isDocumentEdited], "still changed", "not"); [u undo]; event(); is("and the other", n.words, @""); expect(![n isDocumentEdited], "all undone, it isn't changed", "changed"); [u redo]; event(); is("Redo", n.words, @"one"); expect([n isDocumentEdited], "changed again", "not");
  // a field bound to the document commits what was typed
  NSWindowController *c = [[NSWindowController alloc] initWithWindow: d->window]; [n addWindowController: c]; [d->window setDelegate: nil]; NSTextField *f = [[NSTextField alloc] initWithFrame: NSMakeRect(20, 20, 200, 24)]; [[d->window contentView] addSubview: f]; NSObjectController *o = [[NSObjectController alloc] initWithContent: n]; [f bind: @"value" toObject: o withKeyPath: @"selection.words" options: nil]; NSUndoManager *w = [d->window undoManager];
  for (int i = 0; i < 2; i++) { [f selectText: nil]; [d type: i ? @"four" : @"three"]; @try { [o commitEditing]; } @catch (NSException *e) { expect(0, "committing raises nothing", "%s", [[e reason] UTF8String]); } event(); is("the typed value arrived", n.words, i ? @"four" : @"three"); expect([w groupingLevel] == 0, "no step left open", "%ld", (long)[w groupingLevel]); }
} return finish(); }

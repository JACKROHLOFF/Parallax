// text-the-program-sets.m: a program puts text in a view (opening a file, showing the next note, "revert"). That is no act of the person's: Undo must not take it out, and the document must not count as changed.
//   clang -o t text-the-program-sets.m -framework Cocoa && ./t
#include "person.h"
@interface Paper : NSDocument @end
@implementation Paper
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { return [NSData data]; } - (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { return YES; } - (void) makeWindowControllers { }
@end
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; NSUndoManager *u = [t undoManager];
  // CONTROL: what the person types can be undone
  [d begin: @""]; [d rest]; [u removeAllActions]; [d type: @"ab"]; expect([u canUndo], "CONTROL typing can be undone", "no"); [d undoAll]; is("CONTROL and is", [t string], @"");
  [u removeAllActions]; [t setString: @"the opened file"]; [d rest]; expect(![u canUndo], "setString: leaves nothing to undo", "Undo is offered"); [d menu: @selector(undo:)]; is("Undo after opening leaves the text", [t string], @"the opened file");
  [t setString: @"the opened file"]; [d rest]; [u removeAllActions]; [t replaceCharactersInRange: NSMakeRange(0, 3) withString: @"an"]; [d rest]; expect(![u canUndo], "replaceCharactersInRange:withString: leaves nothing to undo", "Undo is offered");
  [t setString: @"one"]; [d rest]; [u removeAllActions]; [t replaceCharactersInRange: NSMakeRange(0, 1) withRTF: [@"{\\rtf1 x}" dataUsingEncoding: NSUTF8StringEncoding]]; [d rest]; expect(![u canUndo], "replaceCharactersInRange:withRTF: neither", "Undo is offered");
  [t setString: @"one"]; [d rest]; [u removeAllActions]; [[t textStorage] replaceCharactersInRange: NSMakeRange(0, 1) withString: @"x"]; [d rest]; expect(![u canUndo], "CONTROL nor a change of the storage", "Undo is offered");
  [t setString: @"file"]; [d rest]; [u removeAllActions]; [t setSelectedRange: NSMakeRange(4, 0)]; [d type: @"s!"]; [d undoAll]; is("typing after it, undone, gives the file again", [t string], @"file"); [d redoAll]; is("and redone", [t string], @"files!");
  // the other half: a command of the program's own ("sort lines", "comment out") asks shouldChangeTextInRange:, changes the storage and says didChangeText. That one the person can undo.
  [t setString: @"b\na"]; [d rest]; [u removeAllActions]; if ([t shouldChangeTextInRange: NSMakeRange(0, 3) replacementString: @"a\nb"]) { [[t textStorage] replaceCharactersInRange: NSMakeRange(0, 3) withString: @"a\nb"]; [t didChangeText]; } [d rest]; expect([u canUndo], "an announced change can be undone", "Undo is grey"); [d undoAll]; is("and is", [t string], @"b\na"); [d redoAll]; is("and redone", [t string], @"a\nb");
  NSArray *two = @[[NSValue valueWithRange: NSMakeRange(0, 1)], [NSValue valueWithRange: NSMakeRange(4, 1)]]; [t setString: @"a b a"]; [d rest]; [u removeAllActions]; if ([t shouldChangeTextInRanges: two replacementStrings: @[@"long", @""]]) { NSTextStorage *s = [t textStorage]; [s beginEditing]; [s replaceCharactersInRange: NSMakeRange(4, 1) withString: @""]; [s replaceCharactersInRange: NSMakeRange(0, 1) withString: @"long"]; [s endEditing]; [t didChangeText]; } [d rest]; [d undoAll]; is("a change in two places at once, undone", [t string], @"a b a"); [d redoAll]; is("and redone", [t string], @"long b ");
  Paper *p = [Paper new]; [p setUndoManager: u]; [u removeAllActions]; [t setString: @"loaded"]; [d rest]; expect(![p isDocumentEdited], "a document just loaded isn't changed", "it is, so closing asks to save");
  [u removeAllActions]; [p updateChangeCount: NSChangeCleared]; [t setSelectedRange: NSMakeRange(6, 0)]; [d type: @"."]; expect([p isDocumentEdited], "CONTROL typing changes it", "not");
} return finish(); }

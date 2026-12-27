// form-by-keyboard.m: a person fills in a form without the mouse: Tab from field to field, Space on a box, arrows in a list of choices, Return for the default button, Escape for Cancel, Command-Z in a field.
//   clang -o t form-by-keyboard.m -framework Cocoa && ./t
#include "person.h"
@interface Form : NSObject { @public int ok, cancel; } @end
@implementation Form - (void) ok: (id) s { ok++; } - (void) cancel: (id) s { cancel++; } @end
static NSTextField *field(NSView *v, float y) { NSTextField *f = [[NSTextField alloc] initWithFrame: NSMakeRect(20, y, 200, 24)]; [v addSubview: f]; return f; }
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; Form *k = [Form new]; NSView *v = [d->window contentView]; NSTextField *a = field(v, 260), *b = field(v, 230), *c = field(v, 200);
  NSButton *box = [[NSButton alloc] initWithFrame: NSMakeRect(20, 170, 200, 20)]; [box setButtonType: NSSwitchButton]; [v addSubview: box];
  NSButton *yes = [[NSButton alloc] initWithFrame: NSMakeRect(200, 20, 90, 32)], *no = [[NSButton alloc] initWithFrame: NSMakeRect(100, 20, 90, 32)]; [yes setTitle: @"OK"]; [no setTitle: @"Cancel"]; for (NSButton *x in @[yes, no]) { [x setBezelStyle: NSRoundedBezelStyle]; [x setTarget: k]; [v addSubview: x]; } [yes setAction: @selector(ok:)]; [no setAction: @selector(cancel:)]; [yes setKeyEquivalent: @"\r"]; [no setKeyEquivalent: @"\x1b"];
  [a setNextKeyView: b]; [b setNextKeyView: c]; [c setNextKeyView: a]; [d->window makeFirstResponder: a];
  [d type: @"Ann"]; [d key: 48 text: @"\t" with: 0]; [d type: @"Lee"]; [d key: 48 text: @"\t" with: 0]; [d type: @"x"]; is("Tab goes from field to field", [NSString stringWithFormat: @"%@|%@|%@", [a stringValue], [b stringValue], [c stringValue]], @"Ann|Lee|x");
  [d key: 48 text: @"\x19" with: NSShiftKeyMask]; [d type: @"Li"]; [d key: 48 text: @"\t" with: 0]; is("Shift-Tab goes back and selects, so typing replaces", [b stringValue], @"Li");
  [d key: 6 text: @"z" with: NSCommandKeyMask]; [d type: @"y"]; [d key: 48 text: @"\t" with: 0]; is("typing over the selected text", [c stringValue], @"y");
  [d->window makeFirstResponder: b]; [d type: @"wrong"]; [d menu: @selector(undo:)]; [d key: 48 text: @"\t" with: 0]; is("undo in a field brings its text back", [b stringValue], @"Li");
  [d->window makeFirstResponder: a]; [d type: @"Bo"]; [d key: 36 text: @"\r" with: 0]; expect(k->ok == 1, "Return in a field presses the default button", "pressed %d times", k->ok); is("and the field's text is there by then", [a stringValue], @"Bo");
  [d->window makeFirstResponder: nil]; [d->window makeFirstResponder: a]; expect([a currentEditor] != nil, "CONTROL the field is being edited", "no editor"); [d type: @"q"]; [d key: 53 text: @"\x1b" with: 0]; expect(k->cancel == 1, "Escape in a field presses Cancel", "pressed %d times", k->cancel);
  [d->window makeFirstResponder: box]; [d key: 49 text: @" " with: 0]; expect([box state] == 1, "Space ticks the box", "not"); [d key: 36 text: @"\r" with: 0]; expect(k->ok == 2, "Return on the box presses the default button", "pressed %d times", k->ok);
  // choosing by arrows
  NSMatrix *m = [[NSMatrix alloc] initWithFrame: NSMakeRect(20, 60, 200, 60) mode: NSRadioModeMatrix prototype: ({ NSButtonCell *x = [NSButtonCell new]; [x setButtonType: NSRadioButton]; x; }) numberOfRows: 3 numberOfColumns: 1]; [v addSubview: m]; [d->window makeFirstResponder: m]; [m selectCellAtRow: 0 column: 0]; [d key: 125 text: @"\uF701" with: NSFunctionKeyMask | NSNumericPadKeyMask]; expect([m selectedRow] == 1, "an arrow goes to the next choice", "row %ld", (long)[m selectedRow]);
} return finish(); }

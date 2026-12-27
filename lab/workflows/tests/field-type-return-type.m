// field-type-return-type.m: a person types in a field, presses Return and types on, as in a chat, a search field, an address bar, a calculator. The keys after Return must arrive.
//   clang -o t field-type-return-type.m -framework Cocoa && ./t
#include "person.h"
@interface Talk : NSObject { @public NSMutableArray *sent; BOOL clear; } @end
@implementation Talk
- (void) send: (NSTextField *) f { [sent addObject: [NSString stringWithString: [f stringValue]]]; if (clear) [f setStringValue: @""]; }
@end
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; Talk *k = [Talk new]; k->sent = [NSMutableArray new]; NSView *v = [d->window contentView];
  for (Class c in @[[NSTextField class], [NSSearchField class], [NSComboBox class]]) {
    NSTextField *f = [[c alloc] initWithFrame: NSMakeRect(10, 250, 200, 26)]; [f setTarget: k]; [f setAction: @selector(send:)]; if (c == [NSSearchField class]) [[f cell] setSendsWholeSearchString: YES]; [v addSubview: f]; NSString *n = NSStringFromClass(c);
    #define L(what) [[NSString stringWithFormat: @"%@: %s", n, what] UTF8String]
    [k->sent removeAllObjects]; k->clear = YES; [d->window makeFirstResponder: f]; [d type: @"hi"]; [d key: 36 text: @"\r" with: 0]; is(L("CONTROL Return sends"), [k->sent componentsJoinedByString: @"|"], @"hi"); [d type: @"there"]; is(L("the next words arrive"), [f stringValue], @"there"); [d key: 36 text: @"\r" with: 0]; is(L("and are sent"), [k->sent componentsJoinedByString: @"|"], @"hi|there");
    k->clear = NO; [d->window makeFirstResponder: nil]; [f setStringValue: @""]; [d->window makeFirstResponder: f]; [d type: @"one"]; [d key: 36 text: @"\r" with: 0]; is(L("the text stays after Return"), [f stringValue], @"one"); [d type: @"two"]; is(L("it is selected, so typing replaces it"), [f stringValue], @"two"); [d->window makeFirstResponder: nil]; [f removeFromSuperview];
  }
} return finish(); }

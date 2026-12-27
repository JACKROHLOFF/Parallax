// find-in-text-and-lists.m: a person looks for something: the find bar of a text, a search field over a list, typing a name in a list.
//   clang -o t find-in-text-and-lists.m -framework Cocoa && ./t
#include "person.h"
@interface Names : NSObject <NSTableViewDataSource, NSTableViewDelegate> { @public NSArray *all, *shown; NSTableView *table; NSSearchField *field; int asked; } @end
@implementation Names
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return [shown count]; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return [shown objectAtIndex: r]; }
- (void) look: (id) sender { asked++; NSString *s = [field stringValue]; [shown release]; shown = [([s length] ? [all filteredArrayUsingPredicate: [NSPredicate predicateWithFormat: @"self contains[cd] %@", s]] : all) retain]; [table reloadData]; }
@end
static NSView *find(NSView *v, Class c) { if ([v isKindOfClass: c]) return v; for (NSView *s in [v subviews]) { NSView *f = find(s, c); if (f) return f; } return nil; }
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; NSMenuItem *m = [[NSMenuItem new] autorelease];
  [t setUsesFindBar: YES]; [d begin: @"the cat sat on the mat, the end"]; [t setSelectedRange: NSMakeRange(0, 0)]; [m setTag: 1 /* NSTextFinderActionShowFindInterface */]; [NSApp sendAction: @selector(performTextFinderAction:) to: nil from: m]; [d rest]; waitFor(0.4, ^BOOL { return NO; });
  NSSearchField *f = (NSSearchField *)find([[d->window contentView] superview] ?: [d->window contentView], [NSSearchField class]); expect(f != nil, "a find bar opens", "no search field in the window");
  if (f) { id r = [d->window firstResponder]; expect(r == f || r == [f currentEditor], "ready to type in", "the keys go to %s", [NSStringFromClass([r class]) UTF8String]); [d type: @"mat"]; waitFor(0.6, ^BOOL { return [t selectedRange].length == 3; }); printf("note typing alone selects \"%s\"\n", [[[t string] substringWithRange: [t selectedRange]] UTF8String]); [d key: 36 text: @"\r" with: 0]; waitFor(1, ^BOOL { return [t selectedRange].length == 3; }); is("Return finds the word", [[t string] substringWithRange: [t selectedRange]], @"mat"); }
  [d->window makeFirstResponder: t]; [t setSelectedRange: NSMakeRange(0, 3)]; [m setTag: 7 /* use the selection */]; [NSApp sendAction: @selector(performTextFinderAction:) to: nil from: m]; [m setTag: 2 /* next */]; [NSApp sendAction: @selector(performTextFinderAction:) to: nil from: m]; [d rest]; is("the selection's word again, the next one", NSStringFromRange([t selectedRange]), @"{15, 3}");
  [NSApp sendAction: @selector(performTextFinderAction:) to: nil from: m]; [NSApp sendAction: @selector(performTextFinderAction:) to: nil from: m]; [d rest]; is("and round to the first", NSStringFromRange([t selectedRange]), @"{0, 3}");

  Names *n = [Names new]; n->all = [@[@"Anna", @"Bertil", @"Cäcilie", @"David", @"Erik", @"Fanny"] retain]; n->shown = [n->all retain]; [[t enclosingScrollView] removeFromSuperview];
  n->field = [[NSSearchField alloc] initWithFrame: NSMakeRect(10, 260, 200, 24)]; [n->field setTarget: n]; [n->field setAction: @selector(look:)]; [[d->window contentView] addSubview: n->field];
  NSScrollView *s = [[NSScrollView alloc] initWithFrame: NSMakeRect(10, 10, 300, 240)]; n->table = [[NSTableView alloc] initWithFrame: [s bounds]]; NSTableColumn *c = [[NSTableColumn alloc] initWithIdentifier: @"name"]; [c setWidth: 280]; [n->table addTableColumn: c]; [n->table setDataSource: n]; [n->table setDelegate: n]; [s setDocumentView: n->table]; [[d->window contentView] addSubview: s]; [n->table reloadData];
  [d->window makeFirstResponder: n->table]; [d type: @"d"]; is("typing a letter in the list goes to the name", [n->table selectedRow] >= 0 ? [n->shown objectAtIndex: [n->table selectedRow]] : @"nothing", @"David");
  [d->window makeFirstResponder: n->field]; [d type: @"an"]; waitFor(1.5, ^BOOL { return [n->shown count] == 2; }); is("typing in the search field filters without Return", [n->shown componentsJoinedByString: @" "], @"Anna Fanny");
  [d key: 36 text: @"\r" with: 0]; is("Return filters", [n->shown componentsJoinedByString: @" "], @"Anna Fanny"); [d key: 53 text: @"\x1b" with: 0]; waitFor(1, ^BOOL { return [n->shown count] == 6; }); is("Escape empties it and shows all", [NSString stringWithFormat: @"%@|%lu", [n->field stringValue], (unsigned long)[n->shown count]], @"|6");
} return finish(); }

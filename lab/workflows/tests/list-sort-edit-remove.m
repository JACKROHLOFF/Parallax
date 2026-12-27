// list-sort-edit-remove.m: a person works in a list: sorts it by a click on the header, changes an entry by a double click, removes one with Delete, selects several, walks with the arrows. Judged is what list and data say.
//   clang -o t list-sort-edit-remove.m -framework Cocoa && ./t
#include "person.h"
@interface List : NSObject <NSTableViewDataSource, NSTableViewDelegate> { @public NSMutableArray *rows; int told, opened; } @end
@implementation List
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return [rows count]; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return [[rows objectAtIndex: r] objectForKey: [c identifier]]; }
- (void) tableView: (NSTableView *) t setObjectValue: (id) o forTableColumn: (NSTableColumn *) c row: (NSInteger) r { [[rows objectAtIndex: r] setObject: o forKey: [c identifier]]; }
- (void) tableView: (NSTableView *) t sortDescriptorsDidChange: (NSArray *) old { [rows sortUsingDescriptors: [t sortDescriptors]]; [t reloadData]; }
- (void) tableViewSelectionDidChange: (NSNotification *) n { told++; } - (void) open: (id) s { opened++; }
@end
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; List *l = [List new]; l->rows = [NSMutableArray new]; for (NSArray *x in @[@[@"pear", @3], @[@"Apple", @10], @[@"fig", @2], @[@"date", @7]]) [l->rows addObject: [NSMutableDictionary dictionaryWithObjects: x forKeys: @[@"name", @"count"]]];
  NSScrollView *s = [[NSScrollView alloc] initWithFrame: NSMakeRect(10, 10, 300, 250)]; NSTableView *t = [[NSTableView alloc] initWithFrame: [s bounds]]; [t setAllowsMultipleSelection: YES];
  for (NSString *i in @[@"name", @"count"]) { NSTableColumn *c = [[NSTableColumn alloc] initWithIdentifier: i]; [c setWidth: 130]; [[c headerCell] setStringValue: i]; [c setEditable: YES]; [c setSortDescriptorPrototype: [NSSortDescriptor sortDescriptorWithKey: i ascending: YES selector: [i isEqual: @"name"] ? @selector(caseInsensitiveCompare:) : @selector(compare:)]]; [t addTableColumn: c]; }
  [t setDataSource: l]; [t setDelegate: l]; [s setDocumentView: t]; [s setHasVerticalScroller: YES]; [[d->window contentView] addSubview: s]; [s tile]; [t reloadData]; [d rest]; NSString *(^names)(void) = ^{ return [[l->rows valueForKey: @"name"] componentsJoinedByString: @" "]; };
  void (^click)(NSPoint, int, NSUInteger) = ^(NSPoint p, int n, NSUInteger f) { for (int i = 1; i <= n; i++) { [d mouse: NSLeftMouseDown at: p clicks: i with: f]; [d mouse: NSLeftMouseUp at: p clicks: i with: f]; } [d rest]; };
  NSPoint (^cell)(int, int) = ^(int c, int r) { NSRect q = [t frameOfCellAtColumn: c row: r]; return [t convertPoint: NSMakePoint(NSMinX(q) + 15, NSMidY(q)) toView: nil]; }; NSPoint (^head)(int) = ^(int c) { NSRect q = [[t headerView] headerRectOfColumn: c]; return [[t headerView] convertPoint: NSMakePoint(NSMidX(q), NSMidY(q)) toView: nil]; };
  click(head(0), 1, 0); is("a click on the header sorts", names(), @"Apple date fig pear"); click(head(0), 1, 0); is("again: the other way round", names(), @"pear fig date Apple"); click(head(1), 1, 0); is("by the number", names(), @"fig pear date Apple");
  click(cell(0, 1), 1, 0); expect([t selectedRow] == 1, "a click selects", "row %ld", (long)[t selectedRow]); expect(l->told > 0, "and the program is told", "no"); NSUInteger fn = NSFunctionKeyMask | NSNumericPadKeyMask; [d key: 125 text: @"\uF701" with: fn]; expect([t selectedRow] == 2, "down goes on", "row %ld", (long)[t selectedRow]); click(cell(0, 3), 1, NSShiftKeyMask); expect([t numberOfSelectedRows] == 2, "Shift-click takes them together", "%ld", (long)[t numberOfSelectedRows]);
  click(cell(0, 0), 1, 0); click(cell(0, 0), 2, 0); expect([t editedRow] == 0, "a double click edits", "row %ld", (long)[t editedRow]); [d type: @"figs"]; [d key: 36 text: @"\r" with: 0]; is("Return keeps the change", names(), @"figs pear date Apple"); expect([d->window firstResponder] == t, "and the list has the keys again", "%s has", [NSStringFromClass([[d->window firstResponder] class]) UTF8String]); [d key: 125 text: @"\uF701" with: fn]; expect([t selectedRow] == 1, "so the arrows go on", "row %ld", (long)[t selectedRow]);
  click(cell(0, 1), 2, 0); [d type: @"oops"]; [d key: 53 text: @"\x1b" with: 0]; is("Escape gives the change up", names(), @"figs pear date Apple"); expect([t editedRow] == -1, "and ends the editing", "still in row %ld", (long)[t editedRow]);
  click(cell(1, 1), 2, 0); [d type: @"5"]; [d key: 48 text: @"\t" with: 0]; is("Tab keeps it", [[[l->rows objectAtIndex: 1] objectForKey: @"count"] description], @"5"); [d->window makeFirstResponder: t];
  [t setDoubleAction: @selector(open:)]; [t setTarget: l]; for (NSTableColumn *c in [t tableColumns]) [c setEditable: NO]; click(cell(0, 2), 2, 0); expect(l->opened == 1, "a double click opens where nothing can be edited", "%d times", l->opened);
  [l->rows removeObjectAtIndex: 3]; [t reloadData]; [d rest]; expect([t selectedRow] < 3, "a shorter list has no selection behind its end", "row %ld", (long)[t selectedRow]);
} return finish(); }

// guest test: rows of a table are selected as on macOS: Command-click adds or takes away one row, Shift-click and Shift-arrows extend from the row where the selection began, and shrink again on the way back.
// Where the right answer comes from: Apple's Mac User Guide, "Select items": Command-click for items that aren't beside each other, Shift-click for a range (support.apple.com/guide/mac-help/mchlp1378);
// selectedRow: "the index of the last selected row or the last row added to the selection" (NSTableView documentation). Shrinking on the way back is everyday behaviour of lists in macOS, not recorded by us.
// NEEDS WINDOWS: a window object, never shown. Control checks: a plain click, a plain arrow key, extending with Shift-Down.
#import <AppKit/AppKit.h>
#include <stdio.h>
#include <string.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
@interface Rows : NSObject <NSTableViewDataSource> @end
@implementation Rows
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return 10; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return [NSString stringWithFormat: @"%ld", (long) r]; }
@end
static NSWindow *window; static NSTableView *table;
static NSString *chosen(void) {
    NSMutableArray *a = [NSMutableArray array]; NSIndexSet *s = [table selectedRowIndexes];
    for (NSUInteger i = [s firstIndex]; i != NSNotFound; i = [s indexGreaterThanIndex: i]) [a addObject: [NSString stringWithFormat: @"%lu", (unsigned long) i]];
    return [a componentsJoinedByString: @" "];
}
static NSEvent *mouse(NSEventType type, NSInteger row, NSUInteger flags) {
    NSRect r = [table rectOfRow: row]; NSPoint p = [table convertPoint: NSMakePoint(NSMinX(r) + 10, NSMidY(r)) toView: nil];
    return [NSEvent mouseEventWithType: type location: p modifierFlags: flags timestamp: [[NSProcessInfo processInfo] systemUptime] windowNumber: [window windowNumber] context: nil eventNumber: 0 clickCount: 1 pressure: 1];
}
static void click(NSInteger row, NSUInteger flags) {
    [NSApp postEvent: mouse(NSEventTypeLeftMouseUp, row, flags) atStart: NO];  // waiting already when the table starts to follow the pointer
    [table mouseDown: mouse(NSEventTypeLeftMouseDown, row, flags)];
    while ([NSApp nextEventMatchingMask: NSEventMaskLeftMouseUp untilDate: [NSDate distantPast] inMode: NSDefaultRunLoopMode dequeue: YES]) ;
}
static void key(unichar k, NSUInteger flags) {
    NSString *s = [NSString stringWithCharacters: &k length: 1];
    [table keyDown: [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: flags | NSEventModifierFlagFunction | NSEventModifierFlagNumericPad timestamp: 0
                                 windowNumber: [window windowNumber] context: nil characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: k == NSDownArrowFunctionKey ? 125 : 126]];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 200, 400) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: YES];
    table = [[NSTableView alloc] initWithFrame: NSMakeRect(0, 0, 200, 400)];
    NSTableColumn *column = [[NSTableColumn alloc] initWithIdentifier: @"a"]; [column setWidth: 180]; [table addTableColumn: column];
    [table setAllowsMultipleSelection: YES]; [table setDataSource: [Rows new]]; [[window contentView] addSubview: table]; [table reloadData];
    const NSUInteger S = NSEventModifierFlagShift, C = NSEventModifierFlagCommand;
    click(2, 0); same("control: a click selects one row", chosen(), @"2");
    click(5, C); same("Command-click adds a row", chosen(), @"2 5");
    same("selectedRow is the row added last", [NSString stringWithFormat: @"%ld", (long) [table selectedRow]], @"5");
    click(2, C); same("Command-click takes a row away", chosen(), @"5");
    click(3, 0); click(6, S); same("Shift-click extends", chosen(), @"3 4 5 6");
    click(5, S); same("Shift-click nearer shrinks to there", chosen(), @"3 4 5");
    click(6, 0); click(8, S); click(4, S); same("Shift-click on the other side turns around the first row", chosen(), @"4 5 6");
    click(3, 0); key(NSDownArrowFunctionKey, 0); same("control: the arrow moves the selection", chosen(), @"4");
    key(NSDownArrowFunctionKey, S); key(NSDownArrowFunctionKey, S); same("control: Shift-Down extends", chosen(), @"4 5 6");
    key(NSUpArrowFunctionKey, S); same("Shift-Up shrinks again", chosen(), @"4 5");
    click(4, 0); key(NSUpArrowFunctionKey, S); key(NSUpArrowFunctionKey, S); same("Shift-Up extends upwards", chosen(), @"2 3 4");
    key(NSDownArrowFunctionKey, S); same("Shift-Down shrinks again", chosen(), @"3 4");
} return end(); }

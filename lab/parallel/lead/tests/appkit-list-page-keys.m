// guest test: Page Down, Page Up, Home and End scroll a list (table, outline) that has the keyboard, and leave its selection alone.
// Where the right answer comes from: Apple's keyboard shortcuts (support.apple.com/102650): "Fn-Down Arrow: Page Down: Scroll down one page", "Fn-Left Arrow: Home: Scroll to the beginning of a document". Which object does it is not documented; the
// key goes from the table up the responder chain to its scroll view. NEEDS WINDOWS: a window object, never shown. Control check: the list is longer than what is seen, and the same scroll by program works.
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
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return 200; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return @"row"; }
@end
static NSWindow *window; static NSTableView *table; static NSScrollView *scroll;
static void key(unichar k) {
    NSString *s = [NSString stringWithCharacters: &k length: 1];
    NSEvent *e = [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: NSEventModifierFlagFunction timestamp: 0 windowNumber: [window windowNumber] context: nil
                                characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: 0];
    [window sendEvent: e];
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.6]];  // it may glide there
}
static CGFloat top(void) { return [[scroll contentView] bounds].origin.y; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 200, 300) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: YES];
    scroll = [[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 200, 300)]; [scroll setHasVerticalScroller: YES];
    table = [[NSTableView alloc] initWithFrame: NSMakeRect(0, 0, 180, 300)]; [table setHeaderView: nil];
    NSTableColumn *column = [[NSTableColumn alloc] initWithIdentifier: @"a"]; [table addTableColumn: column];
    [table setDataSource: [Rows new]]; [scroll setDocumentView: table]; [[window contentView] addSubview: scroll]; [table reloadData]; [window makeKeyAndOrderFront: nil]; [window makeFirstResponder: table]; // (macOS 27.3.1 doesn't scroll in a window that isn't shown)
    [table selectRowIndexes: [NSIndexSet indexSetWithIndex: 1] byExtendingSelection: NO];
    [table scrollRowToVisible: 100]; same("control: the list scrolls by program", top() > 300 ? @"yes" : @"no", @"yes");
    [table scrollRowToVisible: 0]; CGFloat start = top();
    key(NSPageDownFunctionKey); CGFloat page = top() - start; same("Page Down scrolls about a page", page > 200 && page <= 300 ? @"yes" : [NSString stringWithFormat: @"%g points", page], @"yes");
    key(NSEndFunctionKey); same("End scrolls to the last row", NSContainsRect(NSInsetRect([table visibleRect], -1, -1), [table rectOfRow: 199]) ? @"yes" : @"no", @"yes");
    CGFloat last = top(); key(NSPageUpFunctionKey); same("Page Up scrolls back", last - top() > 200 ? @"yes" : @"no", @"yes");
    [table scrollRowToVisible: 100]; key(NSHomeFunctionKey); same("Home scrolls to the first row", NSContainsRect(NSInsetRect([table visibleRect], -1, -1), [table rectOfRow: 0]) && top() < 300 ? @"yes" : @"no", @"yes");
    same("the selection stays", [NSString stringWithFormat: @"%ld", (long) [table selectedRow]], @"1");
} return end(); }

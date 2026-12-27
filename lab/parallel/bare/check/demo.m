#import <AppKit/AppKit.h>
@interface Greeter : NSObject - (instancetype) initWithName: (NSString *) n; - (NSString *) greet; @end
@interface Delegate : NSObject <NSApplicationDelegate, NSTableViewDataSource> { NSWindow *_window; NSTableView *_table; NSArray *_rows; } @end
@implementation Delegate
- (void) applicationDidFinishLaunching: (NSNotification *) n {
  _rows = [@[@"Apples", @"Pears", @"Plums", @"Quinces"] retain];
  _window = [[NSWindow alloc] initWithContentRect: NSMakeRect(200, 200, 420, 280) styleMask: 15 backing: NSBackingStoreBuffered defer: NO]; _window.title = [NSBundle mainBundle].infoDictionary[@"CFBundleName"];
  NSScrollView *s = [[NSScrollView alloc] initWithFrame: NSMakeRect(20, 60, 380, 200)]; s.hasVerticalScroller = YES; s.borderType = NSBezelBorder; _table = [[NSTableView alloc] initWithFrame: s.bounds]; NSTableColumn *c = [[NSTableColumn alloc] initWithIdentifier: @"name"]; c.title = @"Fruit"; c.width = 340; [_table addTableColumn: c]; _table.dataSource = self; s.documentView = _table; [_window.contentView addSubview: s];
  NSButton *b = [NSButton buttonWithTitle: @"Quit" target: NSApp action: @selector(terminate:)]; b.frame = NSMakeRect(310, 14, 90, 32); [_window.contentView addSubview: b]; NSTextField *t = [NSTextField labelWithString: [[[[Greeter alloc] initWithName: @"Darling"] autorelease] greet]]; t.frame = NSMakeRect(20, 20, 200, 20); [_window.contentView addSubview: t];
  [_window makeKeyAndOrderFront: nil]; [_table selectRowIndexes: [NSIndexSet indexSetWithIndex: 1] byExtendingSelection: NO]; printf("launched from %s\n", [[[NSBundle mainBundle] bundlePath] UTF8String]); [b performSelector: @selector(performClick:) withObject: nil afterDelay: 1.0]; }
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return [_rows count]; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return _rows[r]; }
- (void) applicationWillTerminate: (NSNotification *) n { printf("ends by its button\n"); }
@end
int main(int argc, const char **argv) { @autoreleasepool { [NSApplication sharedApplication].delegate = [Delegate new]; NSMenu *m = [NSMenu new]; [m addItemWithTitle: @"" action: nil keyEquivalent: @""]; [NSApp setMainMenu: m]; } return NSApplicationMain(argc, argv); }

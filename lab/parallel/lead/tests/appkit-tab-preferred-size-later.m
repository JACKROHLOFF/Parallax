// Standalone AppKit regression: a controller's new preferredContentSize reaches the controller that contains it (documented for
// -preferredContentSizeDidChangeForViewController:), and the window of a tab view controller takes the size that the chosen tab asks for
// when it appears. Seen on macOS 26: the settings of FSNotes, whose tabs say their size as they appear, open 550 points wide.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;

static void expect(BOOL ok, const char *what) {
    if (!ok) {
        failures++;
        printf("FAIL: %s\n", what);
    }
}

@interface Parent : NSViewController {
  @public
    int _told;
    NSViewController *_by;
}
@end
@implementation Parent
- (void) preferredContentSizeDidChangeForViewController: (NSViewController *) controller {
    [super preferredContentSizeDidChangeForViewController: controller];
    _told++;
    _by = controller;
}
@end

@interface Page : NSViewController {
  @public
    NSSize _wanted;
}
@end
@implementation Page
- (void) loadView {
    [self setView: [[[NSView alloc] initWithFrame: NSMakeRect(0, 0, 300, 200)] autorelease]];
}
- (void) viewWillAppear {
    [super viewWillAppear];
    [self setPreferredContentSize: _wanted];
}
@end

static NSTabViewItem *tab(NSString *label, NSSize size) {
    Page *page = [[[Page alloc] init] autorelease];
    page->_wanted = size;
    NSTabViewItem *item = [NSTabViewItem tabViewItemWithViewController: page];
    [item setLabel: label];
    return item;
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];

    Parent *parent = [[[Parent alloc] init] autorelease];
    NSViewController *child = [[[NSViewController alloc] init] autorelease];
    [parent addChildViewController: child];
    [child setPreferredContentSize: NSMakeSize(120, 80)];
    expect(parent->_told == 1 && parent->_by == child, "the parent hears of a child's new size");

    NSTabViewController *tabs = [[[NSTabViewController alloc] init] autorelease];
    [tabs setTabStyle: NSTabViewControllerTabStyleToolbar];
    [tabs addTabViewItem: tab(@"One", NSMakeSize(550, 495))];
    [tabs addTabViewItem: tab(@"Two", NSMakeSize(560, 300))];
    NSWindow *window = [NSWindow windowWithContentViewController: tabs];
    [window makeKeyAndOrderFront: nil];
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.2]];
    expect(NSEqualSizes([[tabs view] frame].size, NSMakeSize(550, 495)), "the window opens at the size the first tab asks for");
    CGFloat top = NSMaxY([window frame]);
    [tabs setSelectedTabViewItemIndex: 1];
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.6]];
    expect(NSEqualSizes([[tabs view] frame].size, NSMakeSize(560, 300)), "it takes the size of the next tab");
    expect(NSMaxY([window frame]) == top, "and keeps its top edge");
    [[[tabs tabViewItems][0] viewController] setPreferredContentSize: NSMakeSize(700, 700)];
    expect(NSEqualSizes([[tabs view] frame].size, NSMakeSize(560, 300)), "a tab that isn't chosen changes nothing");

    [pool drain];
    if (failures == 0)
        printf("OK\n");
    return failures != 0;
}

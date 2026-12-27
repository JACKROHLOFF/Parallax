// Standalone AppKit regression: the view of a split view controller begins as wide as its items side by side and as high as the highest,
// whatever the split view's own frame was. Seen on macOS 27.3.1 (parallel/nibs): vAmiga's settings, 220 x 362 and 640 x 480 in a split view
// that the file draws 450 x 300, open 860 x 480 (863 with that program's older divider).
#import <AppKit/AppKit.h>
#include <math.h>
#include <stdio.h>

static int failures;

static void expect(BOOL ok, const char *what, NSSize got) {
    if (!ok) {
        failures++;
        printf("FAIL: %s: %g x %g\n", what, got.width, got.height);
    }
}

static NSSplitViewItem *item(CGFloat width, CGFloat height) {
    NSViewController *controller = [[[NSViewController alloc] init] autorelease];
    [controller setView: [[[NSView alloc] initWithFrame: NSMakeRect(0, 0, width, height)] autorelease]];
    return [NSSplitViewItem splitViewItemWithViewController: controller];
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];

    NSSplitViewController *controller = [[[NSSplitViewController alloc] init] autorelease];
    NSSplitView *split = [[[NSSplitView alloc] initWithFrame: NSMakeRect(0, 0, 450, 300)] autorelease];
    [split setVertical: YES];
    [split setDividerStyle: NSSplitViewDividerStyleThin];
    [controller setSplitView: split];
    [controller addSplitViewItem: item(220, 362)];
    [controller addSplitViewItem: item(640, 480)];

    NSSize size = [[controller view] frame].size;
    CGFloat divider = [split dividerThickness];
    expect(fabs(size.width - 860 - divider) <= 1 && size.height == 480, "the view is as large as both items", size);
    NSSize first = [[[controller splitViewItems][0] viewController].view frame].size, second = [[[controller splitViewItems][1] viewController].view frame].size;
    expect(first.width == 220 && first.height == 480, "the first item keeps its width", first);
    expect(second.width == 640 && second.height == 480, "the second one too", second);

    NSWindow *window = [NSWindow windowWithContentViewController: controller];
    size = [[window contentView] frame].size;
    expect(fabs(size.width - 860 - divider) <= 1 && size.height == 480, "and a window for it opens at that size", size);

    [pool drain];
    if (failures == 0)
        printf("OK\n");
    return failures != 0;
}

/* Copyright (C) 2026 Darling Developers

   Licensed under the MIT license, the same as the rest of this project. */

// Touch Bar items are archived in window files, under the keys that Interface Builder's files show. An item that can't
// be read takes the whole window with it. Build without ARC.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
#define CHECK(...) do { if (!(__VA_ARGS__)) { printf("FAIL line %d: %s\n", __LINE__, #__VA_ARGS__); failures++; } } while (0)

static id again(id object) { return [NSKeyedUnarchiver unarchiveObjectWithData: [NSKeyedArchiver archivedDataWithRootObject: object]]; }

int main(void)
{
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSCustomTouchBarItem *item = [[[NSCustomTouchBarItem alloc] initWithIdentifier: @"one"] autorelease];
        NSViewController *controller = [[[NSViewController alloc] init] autorelease];
        [controller setView: [[[NSButton alloc] initWithFrame: NSMakeRect(0, 0, 60, 30)] autorelease]];
        [item setViewController: controller];
        CHECK([item view] == [controller view]);
        [item setCustomizationLabel: @"One"];
        [item setVisibilityPriority: NSTouchBarItemPriorityHigh];

        NSPopoverTouchBarItem *popover = [[[NSPopoverTouchBarItem alloc] initWithIdentifier: @"two"] autorelease];
        [popover setCollapsedRepresentationLabel: @"More"];
        [popover setShowsCloseButton: NO];

        NSTouchBar *bar = [[[NSTouchBar alloc] init] autorelease];
        [bar setTemplateItems: [NSSet setWithObjects: item, popover, nil]];
        [bar setDefaultItemIdentifiers: @[ @"one", @"two" ]];

        NSTouchBar *read = again(bar);
        CHECK([[read defaultItemIdentifiers] isEqual: (@[ @"one", @"two" ])]);
        NSCustomTouchBarItem *one = (id) [read itemForIdentifier: @"one"];
        CHECK([one isKindOfClass: [NSCustomTouchBarItem class]]);
        CHECK([[one customizationLabel] isEqualToString: @"One"]);
        CHECK([one visibilityPriority] == NSTouchBarItemPriorityHigh);
        CHECK([one viewController] != nil);
        NSPopoverTouchBarItem *two = (id) [read itemForIdentifier: @"two"];
        CHECK([[two collapsedRepresentationLabel] isEqualToString: @"More"]);
        CHECK(![two showsCloseButton]);
    }
    if (failures == 0)
        printf("PASS\n");
    return failures != 0;
}

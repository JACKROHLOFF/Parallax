// Standalone AppKit regression: messages that Darling sent itself and nothing answered (compat/shape/unkept.py): -[NSForm selectTextAtIndex:]
// by way of the documented -[NSMatrix selectTextAtRow:column:], and -[NSApplication deactivate], ended the program with "unrecognized selector".
// The expected answers follow the documentation of NSMatrix and NSForm from memory; macOS hasn't been asked yet.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;

static void expect(BOOL ok, const char *what) {
    if (!ok) {
        failures++;
        printf("FAIL: %s\n", what);
    }
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];
    NSWindow *window = [[[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 300, 200) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO] autorelease];
    NSForm *form = [[[NSForm alloc] initWithFrame: NSMakeRect(10, 10, 280, 100)] autorelease];
    [form addEntry: @"Name"];
    [form addEntry: @"Street"];
    [[form cellAtIndex: 1] setStringValue: @"Long Lane"];
    [[window contentView] addSubview: form];
    [window makeKeyAndOrderFront: nil];

    [form selectTextAtIndex: 1];
    expect([form indexOfSelectedItem] == 1, "the entry is selected");
    expect(NSEqualRanges([[form currentEditor] selectedRange], NSMakeRange(0, 9)), "and its whole text");
    expect([form selectTextAtRow: 5 column: 0] == nil, "there is nothing to select beyond the last row");

    [NSApp finishLaunching];
    [NSApp activateIgnoringOtherApps: YES];
    [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.3]];
    [NSApp deactivate];

    [pool drain];
    if (failures == 0)
        printf("OK\n");
    return failures != 0;
}

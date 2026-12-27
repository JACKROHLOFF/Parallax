/* Copyright (C) 2026 Darling Developers

   Licensed under the MIT license, the same as the rest of this project. */

// A key that types text reaches a text view as -insertText:replacementRange: with no range, and the text view's own method
// goes on to -insertText:. Seen in recordings of apps on macOS 27.3.1: subclasses that listen to one or the other are both
// called. Build without ARC.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures, first, second;
#define CHECK(...) do { if (!(__VA_ARGS__)) { printf("FAIL line %d: %s\n", __LINE__, #__VA_ARGS__); failures++; } } while (0)

@interface Listening : NSTextView
@end
@implementation Listening
- (void) insertText: (id) text replacementRange: (NSRange) range {
    CHECK(range.location == NSNotFound);
    first++;
    [super insertText: text replacementRange: range];
}
- (void) insertText: (id) text {
    second++;
    [super insertText: text];
}
@end

int main(void)
{
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 200, 100) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO];
        Listening *view = [[Listening alloc] initWithFrame: NSMakeRect(0, 0, 200, 100)];
        [[window contentView] addSubview: view];
        [window makeKeyAndOrderFront: nil];
        [window makeFirstResponder: view];
        [NSApp sendEvent: [NSEvent keyEventWithType: NSKeyDown location: NSZeroPoint modifierFlags: 0 timestamp: 0 windowNumber: [window windowNumber]
                                            context: nil characters: @"a" charactersIgnoringModifiers: @"a" isARepeat: NO keyCode: 0]];
        CHECK([[view string] isEqualToString: @"a"]);
        CHECK(first == 1);
        CHECK(second == 1);
    }
    if (failures == 0)
        printf("PASS\n");
    return failures != 0;
}

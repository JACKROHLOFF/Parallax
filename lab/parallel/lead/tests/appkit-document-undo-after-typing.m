/* Copyright (C) 2026 Darling Developers

   Licensed under the MIT license, the same as the rest of this project. */

// What is typed into a text view of a document's window can be undone and done again: the document's undo manager
// groups by event and has no group open between events. Build without ARC.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
#define CHECK(...) do { if (!(__VA_ARGS__)) { printf("FAIL line %d: %s\n", __LINE__, #__VA_ARGS__); failures++; } } while (0)

static NSWindow *window;
static void turn(void) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]]; }
static void type(NSString *text)
{
    for (NSUInteger i = 0; i < [text length]; i++) {
        NSString *c = [text substringWithRange: NSMakeRange(i, 1)];
        [NSApp sendEvent: [NSEvent keyEventWithType: NSKeyDown location: NSZeroPoint modifierFlags: 0 timestamp: 0 windowNumber: [window windowNumber]
                                            context: nil characters: c charactersIgnoringModifiers: c isARepeat: NO keyCode: 7]];
        turn();
    }
}

int main(void)
{
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSDocument *document = [[NSDocument alloc] init];
        NSUndoManager *manager = [document undoManager];
        CHECK([manager groupsByEvent]);
        CHECK([manager groupingLevel] == 0);

        window = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 300, 200) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO];
        [document addWindowController: [[[NSWindowController alloc] initWithWindow: window] autorelease]];
        NSTextView *view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 300, 200)];
        [view setString: @"abc"];
        [view setAllowsUndo: YES];
        [[window contentView] addSubview: view];
        [window makeKeyAndOrderFront: nil];
        [window makeFirstResponder: view];
        [view setSelectedRange: NSMakeRange(1, 0)];
        turn();
        CHECK([view undoManager] == manager);

        type(@"xyz");
        CHECK([[view string] isEqualToString: @"axyzbc"]);
        CHECK([manager groupingLevel] == 0);
        CHECK([manager canUndo]);
        @try {
            [window performSelector: @selector(undo:) withObject: nil];
        } @catch (NSException *e) {
            printf("undo raises %s: %s\n", [[e name] UTF8String], [[e reason] UTF8String]);
        }
        CHECK([[view string] isEqualToString: @"abc"]);
        CHECK([manager canRedo]);
        [window performSelector: @selector(redo:) withObject: nil];
        CHECK([[view string] isEqualToString: @"axyzbc"]);
    }
    if (failures == 0)
        printf("PASS\n");
    return failures != 0;
}

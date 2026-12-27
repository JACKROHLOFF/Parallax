// A search field sends its action while the user types: after each letter with sendsSearchStringImmediately, otherwise once when he pauses, and never with sendsWholeSearchString, where Return is waited for.
// Documented by NSSearchField's properties; seen on macOS 27.3.1 in the color panel, whose list is filtered with every letter typed into "Search".
// Needs a window server.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
static void expect(BOOL ok, const char *what) { if (!ok) { fprintf(stderr, "FAIL: %s\n", what); failures++; } }

@interface Target : NSObject { @public NSMutableArray *heard; }
- (void) search: (NSSearchField *) sender;
@end
@implementation Target
- (void) search: (NSSearchField *) sender { [heard addObject: [sender stringValue]]; }
@end

static void type(NSSearchField *field, const char *text) {
    [[field window] makeFirstResponder: field];
    for (; *text != 0; text++) [(NSTextView *) [field currentEditor] insertText: [NSString stringWithFormat: @"%c", *text]];
}
static void rest(void) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 1]]; }

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 300, 100) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO];
    Target *target = [[Target alloc] init]; target->heard = [[NSMutableArray alloc] init];
    NSSearchField *fields[3];
    for (int i = 0; i < 3; i++) {
        fields[i] = [[NSSearchField alloc] initWithFrame: NSMakeRect(10, 10 + 28 * i, 200, 22)];
        [fields[i] setTarget: target]; [fields[i] setAction: @selector(search:)]; [[window contentView] addSubview: fields[i]];
    }
    [window makeKeyAndOrderFront: nil];

    [fields[0] setSendsSearchStringImmediately: YES];
    type(fields[0], "abc");
    expect([target->heard isEqual: [NSArray arrayWithObjects: @"a", @"ab", @"abc", nil]], "immediately: with every letter");
    rest();
    expect([target->heard count] == 3, "immediately: and not once more");

    [window makeFirstResponder: nil]; rest(); [target->heard removeAllObjects];
    type(fields[1], "abc");
    expect([target->heard count] == 0, "otherwise not while he types");
    rest();
    expect([target->heard isEqual: [NSArray arrayWithObject: @"abc"]], "but once when he pauses");

    [window makeFirstResponder: nil]; rest(); [target->heard removeAllObjects];
    [fields[2] setSendsWholeSearchString: YES];
    type(fields[2], "abc"); rest();
    expect([target->heard count] == 0, "the whole string waits for Return");
    [(NSTextView *) [fields[2] currentEditor] insertNewline: nil]; rest();
    expect([target->heard isEqual: [NSArray arrayWithObject: @"abc"]], "and is sent then");
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures != 0;
} }

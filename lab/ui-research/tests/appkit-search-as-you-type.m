// guest test: a search field sends its action while the user types, not only after Return: search as you type.
// Where the right answer comes from: NSSearchFieldCell documentation: sendsWholeSearchString ("YES: the action is sent when the user clicks the search button or presses Return; NO: after each keystroke"), sendsSearchStringImmediately ("NO: after a pause; YES: at each keystroke").
// NEEDS WINDOWS: a window object, never shown. The text goes in through the field editor, as typing does. Control check: the delegate hears of each change.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSMutableArray *sent; static int changes;
@interface Finder : NSObject <NSSearchFieldDelegate> @end
@implementation Finder
- (void) find: (NSSearchField *) f { [sent addObject: [f stringValue]]; }
- (void) controlTextDidChange: (NSNotification *) n { changes++; }
@end
static void settle(double s) { NSDate *until = [NSDate dateWithTimeIntervalSinceNow: s]; while ([until timeIntervalSinceNow] > 0) [[NSRunLoop currentRunLoop] runMode: NSDefaultRunLoopMode beforeDate: until]; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; sent = [NSMutableArray new]; Finder *finder = [Finder new];
    NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, 300, 60) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: YES];
    NSSearchField *f = [[NSSearchField alloc] initWithFrame: NSMakeRect(20, 20, 200, 22)]; [f setTarget: finder]; [f setAction: @selector(find:)]; [f setDelegate: finder]; [[w contentView] addSubview: f];
    [w makeFirstResponder: f]; NSTextView *editor = (NSTextView *) [f currentEditor];
    if (![editor isKindOfClass: [NSTextView class]]) { printf("SKIP the field took no keyboard\n"); return 77; }
    [editor insertText: @"a" replacementRange: NSMakeRange(NSNotFound, 0)]; [editor insertText: @"b" replacementRange: NSMakeRange(NSNotFound, 0)]; settle(2);
    same("control: the delegate heard of two changes", [NSString stringWithFormat: @"%d", changes], @"2");
    same("after a pause the action was sent with what was typed", [sent lastObject], @"ab");
    [sent removeAllObjects]; [f setSendsSearchStringImmediately: YES]; [editor insertText: @"c" replacementRange: NSMakeRange(NSNotFound, 0)]; settle(0.1); same("at once when the program asks for it", [sent lastObject], @"abc");
    [sent removeAllObjects]; [f setSendsSearchStringImmediately: NO]; [f setSendsWholeSearchString: YES]; [editor insertText: @"d" replacementRange: NSMakeRange(NSNotFound, 0)]; settle(2); same("and not before Return when it asks for that", [sent componentsJoinedByString: @"+"], @"");
    [editor doCommandBySelector: @selector(insertNewline:)]; settle(0.1); same("but then", [sent lastObject], @"abcd");
} return end(); }

// guest test: Forward Delete at the end of the text changes nothing, and the delegate is never asked about characters that don't exist.
// Where the right answer comes from: textView:shouldChangeTextInRange:replacementString: is documented with a range of characters of the text; the usual delegate cuts that range out of the string,
// which raises NSRangeException for a range behind the end. To be checked on a Mac: whether macOS asks with an empty range or not at all (both pass here).
// NEEDS WINDOWS: no. Control check: forward delete inside the text asks about one character.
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

@interface Asked : NSObject <NSTextViewDelegate> { @public NSString *outside; NSInteger asked; }
@end
@implementation Asked
- (BOOL) textView: (NSTextView *) v shouldChangeTextInRange: (NSRange) r replacementString: (NSString *) s {
    asked++;
    if (NSMaxRange(r) > [[v string] length]) outside = [NSStringFromRange(r) retain];
    return YES;
}
@end
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSTextView *view = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 300)];
    Asked *delegate = [Asked new]; [view setString: @"abc"]; [view setDelegate: delegate];
    [view setSelectedRange: NSMakeRange(1, 0)]; [view deleteForward: nil];
    same("control: inside the text", [NSString stringWithFormat: @"%@ asked %ld", [view string], (long) delegate->asked], @"ac asked 1");
    [view setSelectedRange: NSMakeRange(2, 0)]; [view deleteForward: nil];
    same("at the end the text stays", [view string], @"ac");
    same("at the end nobody is asked about a range outside the text", delegate->outside ?: @"none", @"none");
    [view setString: @""]; [delegate->outside release]; delegate->outside = nil; [view deleteForward: nil];
    same("in an empty text neither", delegate->outside ?: @"none", @"none");
} return end(); }

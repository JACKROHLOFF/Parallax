// A program for `parallax fast run`: Darling's Foundation and AppKit in an ordinary Linux process.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) {
    @autoreleasepool {
        NSData *data = [NSJSONSerialization dataWithJSONObject: @{@"made by": @"Darling", @"numbers": @[@1, @2, @3]} options: NSJSONWritingSortedKeys error: NULL];
        NSButton *button = [[[NSButton alloc] initWithFrame: NSMakeRect(0, 0, 90, 30)] autorelease];

        [button setTitle: @"Press me"];
        printf("%.*s\n", (int) [data length], (const char *) [data bytes]);
        printf("%s\n", [[button description] UTF8String]);
        printf("its title is \"%s\"\n", [[button title] UTF8String]);
    }
    return 0;
}

// Standalone AppKit regression: an empty text field is as high as a line of its own font, however it became empty. Seen on macOS 27.3.1
// (parallel/nibs, Sparkle's SUStatus.nib and SUUpdateAlert.nib): empty labels of 13 points are 16 points high.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    int failures = 0;
    [NSApplication sharedApplication];

    const CGFloat sizes[] = {11, 13, 20};
    for (int s = 0; s < 3; s++)
        for (int how = 0; how < 4; how++) {
            NSTextField *field = [NSTextField labelWithString: @"x"];
            [field setFont: [NSFont systemFontOfSize: sizes[s]]];
            if (how == 3) {
                [[field cell] setLineBreakMode: NSLineBreakByWordWrapping];
                [[field cell] setWraps: YES];
            }
            CGFloat filled = [field intrinsicContentSize].height;
            if (how == 0 || how == 3)
                [field setStringValue: @""];
            else if (how == 1)
                [field setObjectValue: nil];
            else
                [field setAttributedStringValue: [[[NSAttributedString alloc] initWithString: @""] autorelease]];
            NSSize empty = [field intrinsicContentSize];
            if (empty.height != filled || empty.width > 0) {
                failures++;
                printf("FAIL: font %g, way %d: %g x %g, with a text %g high\n", sizes[s], how, empty.width, empty.height, filled);
            }
        }
    NSTextField *field = [NSTextField labelWithString: @""];
    if ([field intrinsicContentSize].height != 16) {
        failures++;
        printf("FAIL: an empty label is %g high, on macOS 16\n", [field intrinsicContentSize].height);
    }
    [pool drain];
    if (failures == 0)
        printf("OK\n");
    return failures != 0;
}

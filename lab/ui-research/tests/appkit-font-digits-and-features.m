// guest test: digits of the font for digits all have one width, and a font takes the features that a program asks for.
// Where the right answer comes from: NSFont documentation, monospacedDigitSystemFontOfSize:weight: ("all digits have the same width"); SFNTLayoutTypes.h, number spacing 6, monospaced numbers 0; CTFontCopyFeatureSettings ("the current font feature settings").
// NEEDS WINDOWS: no. If the ordinary system font has digits of one width already (a line says so) the first check can't tell anything.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSString *digits(NSFont *f) {
    CGFloat least = 1e9, most = 0;
    for (unichar c = '0'; c <= '9'; c++) { NSString *s = [@"" stringByPaddingToLength: 20 withString: [NSString stringWithCharacters: &c length: 1] startingAtIndex: 0]; CGFloat w = [s sizeWithAttributes: @{ NSFontAttributeName: f }].width; least = MIN(least, w); most = MAX(most, w); }
    return most > 0 && most - least < 1.5 ? @"one width" : [NSString stringWithFormat: @"20 digits take %.1f to %.1f", least, most];
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; NSFont *system = [NSFont systemFontOfSize: 24];
    printf("NOTE the system font here is %s; its digits: %s\n", [[system fontName] UTF8String], [digits(system) UTF8String]);
    same("control: a fixed width font", digits([NSFont userFixedPitchFontOfSize: 24]), @"one width");
    same("the system font for digits", digits([NSFont monospacedDigitSystemFontOfSize: 24 weight: NSFontWeightRegular]), @"one width");
    NSFontDescriptor *d = [[system fontDescriptor] fontDescriptorByAddingAttributes: @{ NSFontFeatureSettingsAttribute: @[@{ NSFontFeatureTypeIdentifierKey: @6, NSFontFeatureSelectorIdentifierKey: @0 }] }];
    NSFont *f = [NSFont fontWithDescriptor: d size: 24]; same("a font made with the feature", digits(f), @"one width");
    NSArray *settings = CFBridgingRelease(CTFontCopyFeatureSettings((__bridge CTFontRef) f)); same("and it says so", [settings count] > 0 ? @"yes" : @"no", @"yes");
} return end(); }

// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMaximumSignificantDigits:]: what macOS 27.3.1 answers.
// Written by a program (parallax fast find) from recorded calls to the public method, from outside. No ARC.
#import <Foundation/Foundation.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>

static int failures;

static void failed(int line, const char *what, NSException *raised)
{
    printf("FAIL line %d: %s%s%s\n", line, what, raised ? " raised " : "", raised ? [[raised name] UTF8String] : "");
    failures++;
}

#define CHECK(...) \
    do { @try { if (!(__VA_ARGS__)) failed(__LINE__, #__VA_ARGS__, nil); } @catch (NSException *e) { failed(__LINE__, #__VA_ARGS__, e); } } while (0)

static NSNumberFormatter *numberFormatter(NSString *l, int style) { NSNumberFormatter *f = [[[NSNumberFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setNumberStyle:(NSNumberFormatterStyle)style]; return f; }

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMaximumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"#,###.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,###.###"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###.###"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMaximumSignificantDigits:1];
            CHECK([[receiver format] isEqual: @"#,###.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,###.###"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###.###"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMaximumSignificantDigits:2];
            CHECK([[receiver format] isEqual: @"#,###.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,###.###"]);
            CHECK([receiver maximumSignificantDigits] == 2);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###.###"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMaximumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"##,###.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##,###.###"]);
            CHECK([receiver maximumSignificantDigits] == 5);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##,###.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"##,###.###"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMaximumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"#,###.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,###.###"]);
            CHECK([receiver maximumSignificantDigits] == 3);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###.###"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMaximumSignificantDigits:1];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244;0,0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001\302\240\342\202\254;#,###.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMaximumSignificantDigits:2];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244;0,0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001\302\240\342\202\254;#,###.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 2);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMaximumSignificantDigits:5];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "##,###.00\302\240\302\244;0,0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001\302\240\342\202\254;##,###.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 5);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "##,###.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "##,###.00\302\240\302\244"]]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"#,###%;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001%;#,###%"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###%"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumSignificantDigits:1];
            CHECK([[receiver format] isEqual: @"#,###%;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001%;#,###%"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###%"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"##,###%;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001%;##,###%"]);
            CHECK([receiver maximumSignificantDigits] == 5);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##,###%"]);
            CHECK([[receiver positiveFormat] isEqual: @"##,###%"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"#,###%;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001%;#,###%"]);
            CHECK([receiver maximumSignificantDigits] == 3);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,###%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###%"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumSignificantDigits:1];
            CHECK([receiver maximumSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumSignificantDigits:2];
            CHECK([receiver maximumSignificantDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumSignificantDigits:5];
            CHECK([receiver maximumSignificantDigits] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumSignificantDigits:3];
            CHECK([receiver maximumSignificantDigits] == 3);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"##########################################;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##########################################"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumSignificantDigits:1];
            CHECK([[receiver format] isEqual: @"##########################################;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##########################################"]);
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumSignificantDigits:2];
            CHECK([[receiver format] isEqual: @"##########################################;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##########################################"]);
            CHECK([receiver maximumSignificantDigits] == 2);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"##########################################;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##########################################"]);
            CHECK([receiver maximumSignificantDigits] == 5);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"##########################################;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;##########################################"]);
            CHECK([receiver maximumSignificantDigits] == 3);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
            CHECK([receiver usesSignificantDigits] == 1);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

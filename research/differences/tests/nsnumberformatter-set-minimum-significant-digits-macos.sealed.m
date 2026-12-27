// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMinimumSignificantDigits:]: what macOS 27.3.1 answers.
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
            [receiver setMinimumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"#,##0.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,##0.###"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumSignificantDigits:1];
            CHECK([[receiver format] isEqual: @"#,##0.###;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#,##0.###"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumSignificantDigits:2];
            CHECK([[receiver format] isEqual: @"#,##0.###;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010;#,##0.###"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 2);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"#,##0.###;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000;#,##0.###"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 5);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"#,##0.###;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000100;#,##0.###"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 3);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumSignificantDigits:0];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumSignificantDigits:1];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumSignificantDigits:2];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 2);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"#,##0%;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000001%;#,##0%"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumSignificantDigits:2];
            CHECK([[receiver format] isEqual: @"#,##0%;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000001%;#,##0%"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 2);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"#,##0%;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000001%;#,##0%"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 5);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"#,##0%;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000001%;#,##0%"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 3);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumSignificantDigits:0];
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumSignificantDigits:1];
            CHECK([receiver maximumSignificantDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumSignificantDigits:2];
            CHECK([receiver maximumSignificantDigits] == 2);
            CHECK([receiver minimumSignificantDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumSignificantDigits:5];
            CHECK([receiver maximumSignificantDigits] == 5);
            CHECK([receiver minimumSignificantDigits] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumSignificantDigits:0];
            CHECK([[receiver format] isEqual: @"#########################################0;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#########################################0"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumSignificantDigits:1];
            CHECK([[receiver format] isEqual: @"#########################################0;0.0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001;#########################################0"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 1);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumSignificantDigits:2];
            CHECK([[receiver format] isEqual: @"#########################################0;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010;#########################################0"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 2);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumSignificantDigits:5];
            CHECK([[receiver format] isEqual: @"#########################################0;0.00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000;#########################################0"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 5);
            CHECK([receiver usesSignificantDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumSignificantDigits:3];
            CHECK([[receiver format] isEqual: @"#########################################0;0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000100;#########################################0"]);
            CHECK([receiver maximumSignificantDigits] == 999);
            CHECK([receiver minimumSignificantDigits] == 3);
            CHECK([receiver usesSignificantDigits] == 1);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

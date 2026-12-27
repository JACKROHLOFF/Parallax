// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMinimumFractionDigits:]: what macOS 27.3.1 answers.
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
            [receiver setMinimumFractionDigits:1];
            CHECK([[receiver format] isEqual: @"#,##0.0##;0.0;#,##0.0##"]);
            CHECK([receiver minimumFractionDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.0##"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.0##"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumFractionDigits:2];
            CHECK([[receiver format] isEqual: @"#,##0.00#;0.00;#,##0.00#"]);
            CHECK([receiver minimumFractionDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.00#"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00#"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumFractionDigits:5];
            CHECK([[receiver format] isEqual: @"#,##0.00000;0.00000;#,##0.00000"]);
            CHECK([receiver maximumFractionDigits] == 5);
            CHECK([receiver minimumFractionDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.00000"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00000"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumFractionDigits:3];
            CHECK([[receiver format] isEqual: @"#,##0.000;0.000;#,##0.000"]);
            CHECK([receiver minimumFractionDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.000"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.000"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumFractionDigits:0];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.##\302\240\302\244;0\302\240\342\202\254;#,##0.##\302\240\302\244"]]);
            CHECK([receiver minimumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,##0.##\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,##0.##\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumFractionDigits:1];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.0#\302\240\302\244;0,0\302\240\342\202\254;#,##0.0#\302\240\302\244"]]);
            CHECK([receiver minimumFractionDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,##0.0#\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,##0.0#\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumFractionDigits:5];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00000\302\240\302\244;0,00000\302\240\342\202\254;#,##0.00000\302\240\302\244"]]);
            CHECK([receiver maximumFractionDigits] == 5);
            CHECK([receiver minimumFractionDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,##0.00000\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,##0.00000\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumFractionDigits:3];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.000\302\240\302\244;0,000\302\240\342\202\254;#,##0.000\302\240\302\244"]]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver minimumFractionDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,##0.000\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,##0.000\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumFractionDigits:2];
            CHECK([[receiver format] isEqual: @"#,##0.00%;0.00%;#,##0.00%"]);
            CHECK([receiver maximumFractionDigits] == 2);
            CHECK([receiver minimumFractionDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.00%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumFractionDigits:5];
            CHECK([[receiver format] isEqual: @"#,##0.00000%;0.00000%;#,##0.00000%"]);
            CHECK([receiver maximumFractionDigits] == 5);
            CHECK([receiver minimumFractionDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.00000%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00000%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumFractionDigits:3];
            CHECK([[receiver format] isEqual: @"#,##0.000%;0.000%;#,##0.000%"]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver minimumFractionDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.000%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.000%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumFractionDigits:2];
            CHECK([receiver maximumFractionDigits] == 2);
            CHECK([receiver minimumFractionDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumFractionDigits:5];
            CHECK([receiver maximumFractionDigits] == 5);
            CHECK([receiver minimumFractionDigits] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumFractionDigits:3];
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver minimumFractionDigits] == 3);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumFractionDigits:1];
            CHECK([[receiver format] isEqual: @"#########################################0.0;0.0;#########################################0.0"]);
            CHECK([receiver maximumFractionDigits] == 1);
            CHECK([receiver minimumFractionDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"#########################################0.0"]);
            CHECK([[receiver positiveFormat] isEqual: @"#########################################0.0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumFractionDigits:3];
            CHECK([[receiver format] isEqual: @"#########################################0.000;0.000;#########################################0.000"]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver minimumFractionDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: @"#########################################0.000"]);
            CHECK([[receiver positiveFormat] isEqual: @"#########################################0.000"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

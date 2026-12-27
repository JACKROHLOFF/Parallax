// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMinimumIntegerDigits:]: what macOS 27.3.1 answers.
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
            [receiver setMinimumIntegerDigits:2];
            CHECK([[receiver format] isEqual: @"#,#00.###;00;#,#00.###"]);
            CHECK([receiver minimumIntegerDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: @"#,#00.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,#00.###"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMinimumIntegerDigits:5];
            CHECK([[receiver format] isEqual: @"00,000.###;00,000;00,000.###"]);
            CHECK([receiver minimumIntegerDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: @"00,000.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"00,000.###"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumIntegerDigits:0];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244;,00\302\240\342\202\254;#,###.00\302\240\302\244"]]);
            CHECK([receiver minimumIntegerDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,###.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumIntegerDigits:2];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,#00.00\302\240\302\244;00,00\302\240\342\202\254;#,#00.00\302\240\302\244"]]);
            CHECK([receiver minimumIntegerDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,#00.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,#00.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumIntegerDigits:5];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "00,000.00\302\240\302\244;00.000,00\302\240\342\202\254;00,000.00\302\240\302\244"]]);
            CHECK([receiver minimumIntegerDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "00,000.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "00,000.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMinimumIntegerDigits:3];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,000.00\302\240\302\244;000,00\302\240\342\202\254;#,000.00\302\240\302\244"]]);
            CHECK([receiver minimumIntegerDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,000.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,000.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumIntegerDigits:0];
            CHECK([[receiver format] isEqual: @"#,###%;0%;#,###%"]);
            CHECK([receiver minimumIntegerDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"#,###%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,###%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumIntegerDigits:2];
            CHECK([[receiver format] isEqual: @"#,#00%;00%;#,#00%"]);
            CHECK([receiver minimumIntegerDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: @"#,#00%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,#00%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMinimumIntegerDigits:5];
            CHECK([[receiver format] isEqual: @"00,000%;00,000%;00,000%"]);
            CHECK([receiver minimumIntegerDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: @"00,000%"]);
            CHECK([[receiver positiveFormat] isEqual: @"00,000%"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumIntegerDigits:1];
            CHECK([receiver maximumIntegerDigits] == 1);
            CHECK([receiver minimumIntegerDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumIntegerDigits:2];
            CHECK([receiver maximumIntegerDigits] == 2);
            CHECK([receiver minimumIntegerDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumIntegerDigits:5];
            CHECK([receiver maximumIntegerDigits] == 5);
            CHECK([receiver minimumIntegerDigits] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMinimumIntegerDigits:3];
            CHECK([receiver maximumIntegerDigits] == 3);
            CHECK([receiver minimumIntegerDigits] == 3);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumIntegerDigits:0];
            CHECK([[receiver format] isEqual: @"##########################################;0;##########################################"]);
            CHECK([receiver minimumIntegerDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"##########################################"]);
            CHECK([[receiver positiveFormat] isEqual: @"##########################################"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumIntegerDigits:2];
            CHECK([[receiver format] isEqual: @"########################################00;00;########################################00"]);
            CHECK([receiver minimumIntegerDigits] == 2);
            CHECK([[receiver negativeFormat] isEqual: @"########################################00"]);
            CHECK([[receiver positiveFormat] isEqual: @"########################################00"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMinimumIntegerDigits:5];
            CHECK([[receiver format] isEqual: @"#####################################00000;00000;#####################################00000"]);
            CHECK([receiver minimumIntegerDigits] == 5);
            CHECK([[receiver negativeFormat] isEqual: @"#####################################00000"]);
            CHECK([[receiver positiveFormat] isEqual: @"#####################################00000"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

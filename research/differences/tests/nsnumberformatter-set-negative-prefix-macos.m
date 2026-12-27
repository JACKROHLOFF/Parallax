// CFLAGS: -framework Foundation
// -[NSNumberFormatter setNegativePrefix:]: what macOS 27.3.1 answers.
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
            [receiver setNegativePrefix:@""];
            CHECK([[receiver negativePrefix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativePrefix:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;a#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"a#,##0.###"]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativePrefix:@""];
            CHECK([[receiver negativePrefix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativePrefix:@"a"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;a#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "a#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativePrefix:@""];
            CHECK([[receiver negativePrefix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativePrefix:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;World#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"World#,##0%"]);
            CHECK([[receiver negativePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativePrefix:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;length#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"length#,##0%"]);
            CHECK([[receiver negativePrefix] isEqual: @"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

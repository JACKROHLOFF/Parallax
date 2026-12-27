// CFLAGS: -framework Foundation
// -[NSNumberFormatter setNegativeFormat:]: what macOS 27.3.1 answers.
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
            [receiver setNegativeFormat:@""];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;"]);
            CHECK([[receiver negativeFormat] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativeFormat:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;a"]);
            CHECK([[receiver negativeFormat] isEqual: @"a"]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativeFormat:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;World"]);
            CHECK([[receiver negativeFormat] isEqual: @"World"]);
            CHECK([[receiver negativePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativeFormat:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;length"]);
            CHECK([[receiver negativeFormat] isEqual: @"length"]);
            CHECK([[receiver negativePrefix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeFormat:@"Hello"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;Hello"]]);
            CHECK([[receiver negativeFormat] isEqual: @"Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeFormat:@""];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;"]]);
            CHECK([[receiver negativeFormat] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeFormat:@"a"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;a"]]);
            CHECK([[receiver negativeFormat] isEqual: @"a"]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeFormat:@"World"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;World"]]);
            CHECK([[receiver negativeFormat] isEqual: @"World"]);
            CHECK([[receiver negativePrefix] isEqual: @"World"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeFormat:@"length"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;length"]]);
            CHECK([[receiver negativeFormat] isEqual: @"length"]);
            CHECK([[receiver negativePrefix] isEqual: @"length"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeFormat:@""];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;"]);
            CHECK([[receiver negativeFormat] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeFormat:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;a"]);
            CHECK([[receiver negativeFormat] isEqual: @"a"]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeFormat:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;World"]);
            CHECK([[receiver negativeFormat] isEqual: @"World"]);
            CHECK([[receiver negativePrefix] isEqual: @"World"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeFormat:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;length"]);
            CHECK([[receiver negativeFormat] isEqual: @"length"]);
            CHECK([[receiver negativePrefix] isEqual: @"length"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeFormat:@""];
            CHECK([[receiver format] isEqual: @"(null);zero point zero;"]);
            CHECK([[receiver negativeFormat] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeFormat:@"a"];
            CHECK([[receiver format] isEqual: @"(null);zero point zero;a"]);
            CHECK([[receiver negativeFormat] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeFormat:@"World"];
            CHECK([[receiver format] isEqual: @"(null);zero point zero;World"]);
            CHECK([[receiver negativeFormat] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"0;0;Hello"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"Hello"]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeFormat:@""];
            CHECK([[receiver format] isEqual: @"0;0;"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeFormat:@"World"];
            CHECK([[receiver format] isEqual: @"0;0;World"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"World"]);
            CHECK([[receiver negativePrefix] isEqual: @"World"]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeFormat:@"length"];
            CHECK([[receiver format] isEqual: @"0;0;length"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"length"]);
            CHECK([[receiver negativePrefix] isEqual: @"length"]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

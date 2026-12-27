// CFLAGS: -framework Foundation
// -[NSNumberFormatter setPositivePrefix:]: what macOS 27.3.1 answers.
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
            [receiver setPositivePrefix:@"a"];
            CHECK([[receiver format] isEqual: @"a#,##0.###;a0;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"a#,##0.###"]);
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setPositivePrefix:@"World"];
            CHECK([[receiver format] isEqual: @"World#,##0.###;World0;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"World#,##0.###"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setPositivePrefix:@"length"];
            CHECK([[receiver format] isEqual: @"length#,##0.###;length0;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"length#,##0.###"]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setPositivePrefix:@"length"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "length#,##0.00\302\240\302\244;length0,00\302\240\342\202\254;-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "length#,##0.00\302\240\302\244"]]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositivePrefix:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello#,##0%;Hello0%;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello#,##0%"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositivePrefix:@"a"];
            CHECK([[receiver format] isEqual: @"a#,##0%;a0%;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"a#,##0%"]);
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositivePrefix:@"World"];
            CHECK([[receiver format] isEqual: @"World#,##0%;World0%;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"World#,##0%"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositivePrefix:@"length"];
            CHECK([[receiver format] isEqual: @"length#,##0%;length0%;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"length#,##0%"]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositivePrefix:@"Hello"];
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositivePrefix:@""];
            CHECK([[receiver positivePrefix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositivePrefix:@"a"];
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositivePrefix:@"World"];
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositivePrefix:@"length"];
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositivePrefix:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello#########################################0;Hello0;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello#########################################0"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositivePrefix:@"a"];
            CHECK([[receiver format] isEqual: @"a#########################################0;a0;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"a#########################################0"]);
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositivePrefix:@"World"];
            CHECK([[receiver format] isEqual: @"World#########################################0;World0;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"World#########################################0"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositivePrefix:@"length"];
            CHECK([[receiver format] isEqual: @"length#########################################0;length0;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"length#########################################0"]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

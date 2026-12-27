// CFLAGS: -framework Foundation
// -[NSNumberFormatter setPercentSymbol:]: what macOS 27.3.1 answers.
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
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPercentSymbol:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0%;0Hello;#,##0%"]);
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
            CHECK([[receiver percentSymbol] isEqual: @"Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPercentSymbol:@""];
            CHECK([[receiver format] isEqual: @"#,##0%;0;#,##0%"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver percentSymbol] isEqual: @""]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPercentSymbol:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0%;0World;#,##0%"]);
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
            CHECK([[receiver percentSymbol] isEqual: @"World"]);
            CHECK([[receiver positiveSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPercentSymbol:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0%;0length;#,##0%"]);
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
            CHECK([[receiver percentSymbol] isEqual: @"length"]);
            CHECK([[receiver positiveSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPercentSymbol:@"World"];
            CHECK([[receiver percentSymbol] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPercentSymbol:@"length"];
            CHECK([[receiver percentSymbol] isEqual: @"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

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
            [receiver setNegativeFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"(null);zero point zero;Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeFormat:@"length"];
            CHECK([[receiver format] isEqual: @"(null);zero point zero;length"]);
            CHECK([[receiver negativeFormat] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeFormat:@"a"];
            CHECK([[receiver format] isEqual: @"0;0;a"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"a"]);
            CHECK([[receiver negativePrefix] isEqual: @"a"]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

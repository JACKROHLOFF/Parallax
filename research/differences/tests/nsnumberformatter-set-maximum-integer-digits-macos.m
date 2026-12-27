// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMaximumIntegerDigits:]: what macOS 27.3.1 answers.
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
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setMaximumIntegerDigits:2];
            CHECK([receiver maximumIntegerDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumIntegerDigits:2];
            CHECK([receiver maximumIntegerDigits] == 2);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMaximumIntegerDigits:3];
            CHECK([receiver maximumIntegerDigits] == 3);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumIntegerDigits:1];
            CHECK([receiver maximumIntegerDigits] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMaximumIntegerDigits:3];
            CHECK([receiver maximumIntegerDigits] == 3);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumIntegerDigits:1];
            CHECK([[receiver format] isEqual: @"0;0;0"]);
            CHECK([receiver maximumIntegerDigits] == 1);
            CHECK([[receiver negativeFormat] isEqual: @"0"]);
            CHECK([[receiver positiveFormat] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMaximumIntegerDigits:3];
            CHECK([[receiver format] isEqual: @"##0;0;##0"]);
            CHECK([receiver maximumIntegerDigits] == 3);
            CHECK([[receiver negativeFormat] isEqual: @"##0"]);
            CHECK([[receiver positiveFormat] isEqual: @"##0"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

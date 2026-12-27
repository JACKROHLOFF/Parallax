// CFLAGS: -framework Foundation
// -[NSNumberFormatter setMultiplier:]: what macOS 27.3.1 answers.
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
#define NEAR(a, b) (fabs((double)(a) - (double)(b)) <= 1e-5 * fmax(1e-3, fabs((double)(b))))

static NSNumberFormatter *numberFormatter(NSString *l, int style) { NSNumberFormatter *f = [[[NSNumberFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setNumberStyle:(NSNumberFormatterStyle)style]; return f; }

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setMultiplier:[NSNumber numberWithInt:5]];
            CHECK([[receiver multiplier] doubleValue] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMultiplier:[NSNumber numberWithInt:5]];
            CHECK([[receiver multiplier] doubleValue] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setMultiplier:[NSNumber numberWithDouble:-2.5]];
            CHECK([[receiver format] isEqual: @"#,##0%;-0%;#,##0%"]);
            CHECK(NEAR([[receiver multiplier] doubleValue], -2.5));
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMultiplier:[NSNumber numberWithInt:5]];
            CHECK([[receiver multiplier] doubleValue] == 5);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setMultiplier:[NSNumber numberWithDouble:-2.5]];
            CHECK(NEAR([[receiver multiplier] doubleValue], -2.5));
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setMultiplier:[NSNumber numberWithInt:5]];
            CHECK([[receiver multiplier] doubleValue] == 5);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

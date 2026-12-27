// CFLAGS: -framework Foundation
// -[NSTimeZone abbreviation]: what macOS 27.3.1 answers.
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

int main(void)
{
    @autoreleasepool {
        [NSTimeZone setDefaultTimeZone: [NSTimeZone timeZoneForSecondsFromGMT: 0]];
        @autoreleasepool {
            NSTimeZone *receiver = [NSTimeZone timeZoneWithName:@"America/New_York"];
            CHECK([[receiver abbreviation] isEqual: @"EST"]);
        }
        @autoreleasepool {
            NSTimeZone *receiver = [NSTimeZone timeZoneForSecondsFromGMT:5400];
            CHECK([[receiver abbreviation] isEqual: @"GMT+1:30"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// CFLAGS: -framework Foundation
// -[NSCalendar dateWithEra:year:month:day:hour:minute:second:nanosecond:]: what macOS 27.3.1 answers.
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
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateWithEra:0 year:0 month:0 day:0 hour:0 minute:0 second:0 nanosecond:0] timeIntervalSinceReferenceDate] - -181816444800) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateWithEra:-1 year:-1 month:5 day:2 hour:2 minute:5 second:1 nanosecond:1] timeIntervalSinceReferenceDate] - -181831557299) < 0.002);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

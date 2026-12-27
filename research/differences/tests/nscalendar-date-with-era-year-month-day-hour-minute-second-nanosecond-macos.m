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

static NSCalendar *gregorian(void) { NSCalendar *c = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierGregorian] autorelease]; [c setTimeZone:[NSTimeZone timeZoneWithName:@"America/New_York"]]; [c setLocale:[NSLocale localeWithLocaleIdentifier:@"en_US"]]; return c; }

int main(void)
{
    @autoreleasepool {
        [NSTimeZone setDefaultTimeZone: [NSTimeZone timeZoneForSecondsFromGMT: 0]];
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK(fabs([[receiver dateWithEra:3 year:5 month:-1 day:2 hour:1 minute:0 second:3 nanosecond:5] timeIntervalSinceReferenceDate] - -62993009035) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateWithEra:-1 year:0 month:-1 day:0 hour:-1 minute:0 second:-1 nanosecond:0] timeIntervalSinceReferenceDate] - -181818954001) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateWithEra:-1 year:2 month:5 day:1 hour:0 minute:3 second:5 nanosecond:3] timeIntervalSinceReferenceDate] - -181737129415) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateWithEra:-1 year:0 month:5 day:-1 hour:3 minute:2 second:1 nanosecond:5] timeIntervalSinceReferenceDate] - -181801227479) < 0.002);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

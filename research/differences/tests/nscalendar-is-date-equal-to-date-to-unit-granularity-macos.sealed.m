// CFLAGS: -framework Foundation
// -[NSCalendar isDate:equalToDate:toUnitGranularity:]: what macOS 27.3.1 answers.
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
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] toUnitGranularity:0] == 0);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] toUnitGranularity:3] == 0);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] toUnitGranularity:-1] == 0);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] toUnitGranularity:0] == 0);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] toUnitGranularity:3] == 0);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver isDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] equalToDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] toUnitGranularity:3] == 0);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

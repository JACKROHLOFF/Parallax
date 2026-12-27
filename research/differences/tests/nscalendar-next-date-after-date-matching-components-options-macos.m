// CFLAGS: -framework Foundation
// -[NSCalendar nextDateAfterDate:matchingComponents:options:]: what macOS 27.3.1 answers.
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

static NSDateComponents *components(void) { NSDateComponents *c = [[[NSDateComponents alloc] init] autorelease]; [c setYear:2024]; [c setMonth:2]; [c setDay:30]; [c setHour:25]; [c setMinute:-5]; return c; }

int main(void)
{
    @autoreleasepool {
        [NSTimeZone setDefaultTimeZone: [NSTimeZone timeZoneForSecondsFromGMT: 0]];
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver nextDateAfterDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] matchingComponents:components() options:0] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver nextDateAfterDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] matchingComponents:components() options:3] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver nextDateAfterDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] matchingComponents:components() options:3] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver nextDateAfterDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] matchingComponents:components() options:3] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver nextDateAfterDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] matchingComponents:components() options:1] == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

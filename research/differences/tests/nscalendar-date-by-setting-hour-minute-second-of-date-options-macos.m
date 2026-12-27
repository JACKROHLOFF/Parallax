// CFLAGS: -framework Foundation
// -[NSCalendar dateBySettingHour:minute:second:ofDate:options:]: what macOS 27.3.1 answers.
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
            CHECK(fabs([[receiver dateBySettingHour:0 minute:0 second:5 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:3] timeIntervalSinceReferenceDate] - -68395) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK([receiver dateBySettingHour:5 minute:0 second:-1 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:0] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK(fabs([[receiver dateBySettingHour:5 minute:2 second:0 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:2] timeIntervalSinceReferenceDate] - 699944520) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver dateBySettingHour:-1 minute:0 second:0 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:4] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK(fabs([[receiver dateBySettingHour:0 minute:0 second:0 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:0] timeIntervalSinceReferenceDate] - 0) < 0.002);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver dateBySettingHour:1 minute:2 second:-1 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:-1] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver dateBySettingHour:2 minute:-1 second:1 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:-1] == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

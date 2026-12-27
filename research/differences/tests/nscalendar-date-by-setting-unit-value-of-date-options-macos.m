// CFLAGS: -framework Foundation
// -[NSCalendar dateBySettingUnit:value:ofDate:options:]: what macOS 27.3.1 answers.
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
            CHECK([receiver dateBySettingUnit:1 value:2 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:4] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK([receiver dateBySettingUnit:2 value:5 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:2] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK([receiver dateBySettingUnit:-1 value:5 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:2] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK([receiver dateBySettingUnit:-1 value:3 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:4] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = gregorian();
            CHECK([receiver dateBySettingUnit:2 value:-1 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:-1] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease];
            CHECK([receiver dateBySettingUnit:1 value:2 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:1000] options:4] == nil);
        }
        @autoreleasepool {
            NSCalendar *receiver = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease];
            CHECK([receiver dateBySettingUnit:2 value:0 ofDate:[NSDate dateWithTimeIntervalSinceReferenceDate:7e8] options:1] == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

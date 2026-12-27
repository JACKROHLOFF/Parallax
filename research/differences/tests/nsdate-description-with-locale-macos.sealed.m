// CFLAGS: -framework Foundation
// -[NSDate descriptionWithLocale:]: what macOS 27.3.1 answers.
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
            NSDate *receiver = [NSDate dateWithTimeIntervalSinceReferenceDate:0];
            CHECK([[receiver descriptionWithLocale:[NSNumber numberWithInt:7]] isEqual: [NSString stringWithUTF8String: "Monday, January 1, 2001 at 12:00:00\342\200\257AM Greenwich Mean Time"]]);
        }
        @autoreleasepool {
            NSDate *receiver = [NSDate dateWithTimeIntervalSinceReferenceDate:0];
            CHECK([[receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"]] isEqual: [NSString stringWithUTF8String: "Monday, January 1, 2001 at 12:00:00\342\200\257AM Greenwich Mean Time"]]);
        }
        @autoreleasepool {
            NSDate *receiver = [NSDate dateWithTimeIntervalSinceReferenceDate:788918400.25];
            CHECK([[receiver descriptionWithLocale:[NSNumber numberWithInt:7]] isEqual: [NSString stringWithUTF8String: "Thursday, January 1, 2026 at 12:00:00\342\200\257AM Greenwich Mean Time"]]);
        }
        @autoreleasepool {
            NSDate *receiver = [NSDate dateWithTimeIntervalSinceReferenceDate:-1e9];
            CHECK([[receiver descriptionWithLocale:@"Hello"] isEqual: [NSString stringWithUTF8String: "Thursday, April 24, 1969 at 10:13:20\342\200\257PM GMT+00:00"]]);
        }
        @autoreleasepool {
            NSDate *receiver = [NSDate dateWithTimeIntervalSinceReferenceDate:-1e9];
            CHECK([[receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"]] isEqual: [NSString stringWithUTF8String: "Thursday, April 24, 1969 at 10:13:20\342\200\257PM GMT+00:00"]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

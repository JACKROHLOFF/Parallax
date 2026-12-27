// CFLAGS: -framework Foundation
// -[NSDateFormatter setTimeStyle:]: what macOS 27.3.1 answers.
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

static NSDateFormatter *dateFormatter(NSString *l) { NSDateFormatter *f = [[[NSDateFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setTimeZone:[NSTimeZone timeZoneForSecondsFromGMT:3600]]; [f setDateStyle:NSDateFormatterMediumStyle]; [f setTimeStyle:NSDateFormatterShortStyle]; return f; }

int main(void)
{
    @autoreleasepool {
        [NSTimeZone setDefaultTimeZone: [NSTimeZone timeZoneForSecondsFromGMT: 0]];
        @autoreleasepool {
            NSDateFormatter *receiver = dateFormatter(@"en_US");
            [receiver setTimeStyle:2];
            CHECK([[receiver dateFormat] isEqual: [NSString stringWithUTF8String: "MMM d, y 'at' h:mm:ss\342\200\257a"]]);
            CHECK([receiver timeStyle] == 2);
        }
        @autoreleasepool {
            NSDateFormatter *receiver = dateFormatter(@"de_DE");
            [receiver setTimeStyle:-1];
            CHECK([[receiver dateFormat] isEqual: @"dd.MM.y, HH:mm:ss"]);
            CHECK([receiver timeStyle] == 18446744073709551615ULL);
        }
        @autoreleasepool {
            NSDateFormatter *receiver = dateFormatter(@"ja_JP");
            [receiver setTimeStyle:-1];
            CHECK([[receiver dateFormat] isEqual: @"y/MM/dd H:mm:ss"]);
            CHECK([receiver timeStyle] == 18446744073709551615ULL);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

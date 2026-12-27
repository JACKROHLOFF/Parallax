// CFLAGS: -framework Foundation
// -[NSDateFormatter setDoesRelativeDateFormatting:]: what macOS 27.3.1 answers.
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
            NSDateFormatter *receiver = dateFormatter(@"de_DE");
            [receiver setDoesRelativeDateFormatting:1];
            CHECK([receiver doesRelativeDateFormatting] == 1);
            CHECK([receiver formattingContext] == 3);
        }
        @autoreleasepool {
            NSDateFormatter *receiver = dateFormatter(@"ja_JP");
            [receiver setDoesRelativeDateFormatting:1];
            CHECK([receiver doesRelativeDateFormatting] == 1);
            CHECK([receiver formattingContext] == 3);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

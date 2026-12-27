// CFLAGS: -framework Foundation
// -[NSDateIntervalFormatter setDateStyle:]: what macOS 27.3.1 answers.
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
            NSDateIntervalFormatter *receiver = [[[NSClassFromString(@"NSDateIntervalFormatter") alloc] init] autorelease];
            [receiver setDateStyle:0];
            CHECK([receiver dateStyle] == 0);
            CHECK([[receiver dateTemplate] isEqual: [NSString stringWithUTF8String: "h:mm\342\200\257a"]]);
        }
        @autoreleasepool {
            NSDateIntervalFormatter *receiver = [[[NSClassFromString(@"NSDateIntervalFormatter") alloc] init] autorelease];
            [receiver setDateStyle:2];
            CHECK([receiver dateStyle] == 2);
            CHECK([[receiver dateTemplate] isEqual: [NSString stringWithUTF8String: "MMM d, y 'at' h:mm\342\200\257a"]]);
        }
        @autoreleasepool {
            NSDateIntervalFormatter *receiver = [[[NSClassFromString(@"NSDateIntervalFormatter") alloc] init] autorelease];
            [receiver setDateStyle:3];
            CHECK([receiver dateStyle] == 3);
            CHECK([[receiver dateTemplate] isEqual: [NSString stringWithUTF8String: "MMMM d, y 'at' h:mm\342\200\257a"]]);
        }
        @autoreleasepool {
            NSDateIntervalFormatter *receiver = [[[NSClassFromString(@"NSDateIntervalFormatter") alloc] init] autorelease];
            [receiver setDateStyle:4];
            CHECK([receiver dateStyle] == 4);
            CHECK([[receiver dateTemplate] isEqual: [NSString stringWithUTF8String: "EEEE, MMMM d, y 'at' h:mm\342\200\257a"]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

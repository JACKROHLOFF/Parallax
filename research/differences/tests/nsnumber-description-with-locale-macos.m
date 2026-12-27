// CFLAGS: -framework Foundation
// -[NSNumber descriptionWithLocale:]: what macOS 27.3.1 answers.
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
#define CHECK_RAISES(which, ...) \
    do { NSString *name = nil; @try { (void)(__VA_ARGS__); } @catch (NSException *e) { name = [e name]; } if (![name isEqual: which]) failed(__LINE__, #__VA_ARGS__ " has to raise " #which, nil); } while (0)

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithDouble:3.75];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver descriptionWithLocale:[NSNumber numberWithInt:7]]);
        }
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithDouble:3.75];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"]]);
        }
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithBool:YES];
            CHECK([[receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"]] isEqual: @"1"]);
        }
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithDouble:NAN];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"]]);
        }
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithDouble:1e300];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver descriptionWithLocale:@"Hello"]);
        }
        @autoreleasepool {
            NSNumber *receiver = [NSNumber numberWithDouble:1e300];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver descriptionWithLocale:[NSNumber numberWithInt:7]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

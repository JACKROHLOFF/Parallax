// CFLAGS: -framework Foundation
// +[NSJSONSerialization JSONObjectWithData:options:error:]: what macOS 27.3.1 answers.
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
            NSError *error = nil;
            __typeof__([NSJSONSerialization JSONObjectWithData:[NSData dataWithBytes:"abc" length:3] options:0 error:&error]) answer = [NSJSONSerialization JSONObjectWithData:[NSData dataWithBytes:"abc" length:3] options:0 error:&error];
            CHECK(answer == nil);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 3840);
        }
        @autoreleasepool {
            NSError *error = nil;
            __typeof__([NSJSONSerialization JSONObjectWithData:[NSData data] options:2 error:&error]) answer = [NSJSONSerialization JSONObjectWithData:[NSData data] options:2 error:&error];
            CHECK(answer == nil);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 3840);
        }
        @autoreleasepool {
            NSError *error = nil;
            __typeof__([NSJSONSerialization JSONObjectWithData:[NSData dataWithBytes:"abc" length:3] options:4 error:&error]) answer = [NSJSONSerialization JSONObjectWithData:[NSData dataWithBytes:"abc" length:3] options:4 error:&error];
            CHECK(answer == nil);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 3840);
        }
        @autoreleasepool {
            NSError *error = nil;
            CHECK_RAISES(@"NSInvalidArgumentException", [NSJSONSerialization JSONObjectWithData:[NSData data] options:-1 error:&error]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// CFLAGS: -framework Foundation
// -[NSURL checkResourceIsReachableAndReturnError:]: what macOS 27.3.1 answers.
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
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            NSError *error = nil;
            __typeof__([receiver checkResourceIsReachableAndReturnError:&error]) answer = [receiver checkResourceIsReachableAndReturnError:&error];
            CHECK(answer == 0);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 260);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            NSError *error = nil;
            __typeof__([receiver checkResourceIsReachableAndReturnError:&error]) answer = [receiver checkResourceIsReachableAndReturnError:&error];
            CHECK(answer == 0);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 262);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

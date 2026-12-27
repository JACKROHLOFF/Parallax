// CFLAGS: -framework Foundation
// -[NSURL setResourceValues:error:]: what macOS 27.3.1 answers.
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
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            NSError *error = nil;
            __typeof__([receiver setResourceValues:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error]) answer = [receiver setResourceValues:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error];
            CHECK(answer == 1);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            NSError *error = nil;
            __typeof__([receiver setResourceValues:[NSDictionary dictionary] error:&error]) answer = [receiver setResourceValues:[NSDictionary dictionary] error:&error];
            CHECK(answer == 1);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            NSError *error = nil;
            __typeof__([receiver setResourceValues:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error]) answer = [receiver setResourceValues:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error];
            CHECK(answer == 1);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            NSError *error = nil;
            __typeof__([receiver setResourceValues:[NSDictionary dictionary] error:&error]) answer = [receiver setResourceValues:[NSDictionary dictionary] error:&error];
            CHECK(answer == 1);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            NSError *error = nil;
            __typeof__([receiver setResourceValues:[NSDictionary dictionary] error:&error]) answer = [receiver setResourceValues:[NSDictionary dictionary] error:&error];
            CHECK(answer == 1);
            CHECK(error == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

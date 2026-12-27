// CFLAGS: -framework Foundation
// -[NSURL propertyForKey:]: what macOS 27.3.1 answers.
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
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            CHECK([receiver propertyForKey:@"Hello"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            CHECK([receiver propertyForKey:@""] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            CHECK([receiver propertyForKey:@"World"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"];
            CHECK([receiver propertyForKey:@"length"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            CHECK([receiver propertyForKey:@"Hello"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            CHECK([receiver propertyForKey:@""] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            CHECK([receiver propertyForKey:@"a"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL fileURLWithPath:@"/private/tmp/x.txt"];
            CHECK([receiver propertyForKey:@"World"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([receiver propertyForKey:@"Hello"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([receiver propertyForKey:@""] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([receiver propertyForKey:@"World"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([receiver propertyForKey:@"length"] == nil);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver propertyForKey:@""]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver propertyForKey:@"a"]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver propertyForKey:@"World"]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver propertyForKey:@"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

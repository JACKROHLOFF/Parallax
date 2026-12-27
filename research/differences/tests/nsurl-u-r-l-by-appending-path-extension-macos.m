// CFLAGS: -framework Foundation
// -[NSURL URLByAppendingPathExtension:]: what macOS 27.3.1 answers.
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
            CHECK([[[receiver URLByAppendingPathExtension:@""] absoluteString] isEqual: @"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([[[receiver URLByAppendingPathExtension:@"a"] absoluteString] isEqual: @"http://example.com/a/rel/path.a"]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]];
            CHECK([[[receiver URLByAppendingPathExtension:@"World"] absoluteString] isEqual: @"http://example.com/a/rel/path.World"]);
        }
        @autoreleasepool {
            NSURL *receiver = [NSURL URLWithString:@"mailto:a@example.com"];
            CHECK([receiver URLByAppendingPathExtension:@"World"] == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

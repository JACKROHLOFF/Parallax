// CFLAGS: -framework Foundation
// -[NSString characterAtIndex:]: what macOS 27.3.1 answers.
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
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver characterAtIndex:1]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver characterAtIndex:3]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK([receiver characterAtIndex:0] == 97);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK([receiver characterAtIndex:2] == 98);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK([receiver characterAtIndex:3] == 47);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

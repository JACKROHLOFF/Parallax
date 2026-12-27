// CFLAGS: -framework Foundation
// -[NSMutableString replaceCharactersInRange:withString:]: what macOS 27.3.1 answers.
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
            NSMutableString *receiver = [NSMutableString stringWithString:@"Hello World"];
            [receiver replaceCharactersInRange:NSMakeRange(0, 0) withString:@"Hello"];
            CHECK([receiver isEqual: @"HelloHello World"]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString stringWithString:@"Hello World"];
            [receiver replaceCharactersInRange:NSMakeRange(0, 3) withString:@"Hello"];
            CHECK([receiver isEqual: @"Hellolo World"]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString stringWithString:@"Hello World"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceCharactersInRange:NSMakeRange(2, 1000) withString:@"Hello"]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString stringWithString:@"Hello World"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceCharactersInRange:NSMakeRange(NSNotFound, 0) withString:@"Hello"]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            [receiver replaceCharactersInRange:NSMakeRange(0, 0) withString:@"Hello"];
            CHECK([receiver isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceCharactersInRange:NSMakeRange(2, 1000) withString:@"Hello"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

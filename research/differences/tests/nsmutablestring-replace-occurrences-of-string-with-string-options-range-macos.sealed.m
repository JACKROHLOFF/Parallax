// CFLAGS: -framework Foundation
// -[NSMutableString replaceOccurrencesOfString:withString:options:range:]: what macOS 27.3.1 answers.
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
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:-1 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString stringWithString:@"Hello World"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"a" withString:@"a" options:1 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"" withString:@"Hello" options:3 range:NSMakeRange(1, 4)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"length" withString:@"Hello" options:3 range:NSMakeRange(1, 4)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:[NSString stringWithUTF8String:"\xc3\xa4\xf0\x9f\x91\xa7"] withString:@"Hello" options:2 range:NSMakeRange(0, 3)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"World" withString:@"Hello" options:3 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSMutableString *receiver = [NSMutableString string];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver replaceOccurrencesOfString:@"Hello" withString:@"length" options:-1 range:NSMakeRange(NSNotFound, 0)]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

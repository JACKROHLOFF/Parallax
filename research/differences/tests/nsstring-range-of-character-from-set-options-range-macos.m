// CFLAGS: -framework Foundation
// -[NSString rangeOfCharacterFromSet:options:range:]: what macOS 27.3.1 answers.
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
            CHECK(NSEqualRanges([receiver rangeOfCharacterFromSet:[NSCharacterSet decimalDigitCharacterSet] options:0 range:NSMakeRange(0, 0)], NSMakeRange(NSNotFound, 0)));
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSRangeException", [receiver rangeOfCharacterFromSet:[NSCharacterSet decimalDigitCharacterSet] options:0 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"Hello World";
            CHECK(NSEqualRanges([receiver rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet] options:2 range:NSMakeRange(0, 0)], NSMakeRange(NSNotFound, 0)));
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSRangeException", [receiver rangeOfCharacterFromSet:[NSCharacterSet decimalDigitCharacterSet] options:4 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK(NSEqualRanges([receiver rangeOfCharacterFromSet:[NSCharacterSet decimalDigitCharacterSet] options:2 range:NSMakeRange(0, 0)], NSMakeRange(NSNotFound, 0)));
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK_RAISES(@"NSRangeException", [receiver rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet] options:1 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK_RAISES(@"NSRangeException", [receiver rangeOfCharacterFromSet:[NSCharacterSet whitespaceCharacterSet] options:3 range:NSMakeRange(NSNotFound, 0)]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

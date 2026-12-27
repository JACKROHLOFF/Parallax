// CFLAGS: -framework Foundation
// -[NSString lineRangeForRange:]: what macOS 27.3.1 answers.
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
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver lineRangeForRange:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"Hello World";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver lineRangeForRange:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver lineRangeForRange:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK(NSEqualRanges([receiver lineRangeForRange:NSMakeRange(0, 3)], NSMakeRange(0, 10)));
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver lineRangeForRange:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK(NSEqualRanges([receiver lineRangeForRange:NSMakeRange(0, 0)], NSMakeRange(0, 18)));
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK(NSEqualRanges([receiver lineRangeForRange:NSMakeRange(1, 4)], NSMakeRange(0, 18)));
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

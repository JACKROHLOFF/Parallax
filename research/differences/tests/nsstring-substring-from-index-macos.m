// CFLAGS: -framework Foundation
// -[NSString substringFromIndex:]: what macOS 27.3.1 answers.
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
            CHECK_RAISES(@"NSRangeException", [receiver substringFromIndex:5]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSRangeException", [receiver substringFromIndex:3]);
        }
        @autoreleasepool {
            NSString *receiver = @"Hello World";
            CHECK([[receiver substringFromIndex:0] isEqual: @"Hello World"]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([[receiver substringFromIndex:5] isEqual: @"5abc "]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([[receiver substringFromIndex:5] isEqual: @"y/../z.tar.gz"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

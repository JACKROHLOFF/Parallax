// CFLAGS: -framework Foundation
// -[NSString dataUsingEncoding:]: what macOS 27.3.1 answers.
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
            NSString *receiver = @"";
            CHECK([[receiver dataUsingEncoding:0] isEqual: [NSData dataWithBytes: "" length: 0]]);
        }
        @autoreleasepool {
            NSString *receiver = @"Hello World";
            CHECK([[receiver dataUsingEncoding:5] isEqual: [NSData dataWithBytes: "\x48\x65\x6c\x6c\x6f\x20\x57\x6f\x72\x6c\x64" length: 11]]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK([[receiver dataUsingEncoding:0] isEqual: [NSData dataWithBytes: "\x61\x2f\x62\x2f\x63\x2e\x74\x78\x74" length: 9]]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([[receiver dataUsingEncoding:0] isEqual: [NSData dataWithBytes: "\x20\x20\x34\x32\x2e\x35\x61\x62\x63\x20" length: 10]]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([[receiver dataUsingEncoding:5] isEqual: [NSData dataWithBytes: "\x7e\x2f\x78\x2f\x2f\x79\x2f\x2e\x2e\x2f\x7a\x2e\x74\x61\x72\x2e\x67\x7a" length: 18]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

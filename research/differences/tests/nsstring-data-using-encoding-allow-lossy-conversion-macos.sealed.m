// CFLAGS: -framework Foundation
// -[NSString dataUsingEncoding:allowLossyConversion:]: what macOS 27.3.1 answers.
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
            NSString *receiver = @"Hello World";
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x48\x65\x6c\x6c\x6f\x20\x57\x6f\x72\x6c\x64" length: 11]]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x61\x2f\x62\x2f\x63\x2e\x74\x78\x74" length: 9]]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x7e\x2f\x78\x2f\x2f\x79\x2f\x2e\x2e\x2f\x7a\x2e\x74\x61\x72\x2e\x67\x7a" length: 18]]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x6c\x69\x6e\x65\x20\x6f\x6e\x65\x0a\x6c\x69\x6e\x65\x20\x74\x77\x6f\x0d\x0a\x74\x68\x72\x65\x65" length: 24]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

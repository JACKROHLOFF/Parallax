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
            NSString *receiver = @"";
            CHECK([[receiver dataUsingEncoding:1 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "" length: 0]]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK([[receiver dataUsingEncoding:5 allowLossyConversion:0] isEqual: [NSData dataWithBytes: "" length: 0]]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK([[receiver dataUsingEncoding:3 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "" length: 0]]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x20\x20\x34\x32\x2e\x35\x61\x62\x63\x20" length: 10]]);
        }
        @autoreleasepool {
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK([[receiver dataUsingEncoding:0 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x3f\x3f\x20\x3f\x3f\x20\x3f\x3f\x3f\x3f\x3f" length: 11]]);
        }
        @autoreleasepool {
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK([[receiver dataUsingEncoding:1 allowLossyConversion:1] isEqual: [NSData dataWithBytes: "\x61\x6f\x20\x3f\x3f\x20\x3f\x3f\x3f" length: 9]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

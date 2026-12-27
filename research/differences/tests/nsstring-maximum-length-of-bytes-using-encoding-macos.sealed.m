// CFLAGS: -framework Foundation
// -[NSString maximumLengthOfBytesUsingEncoding:]: what macOS 27.3.1 answers.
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
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK([receiver maximumLengthOfBytesUsingEncoding:3] == 33);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([receiver maximumLengthOfBytesUsingEncoding:3] == 54);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([receiver maximumLengthOfBytesUsingEncoding:3] == 72);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

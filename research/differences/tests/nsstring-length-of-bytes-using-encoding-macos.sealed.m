// CFLAGS: -framework Foundation
// -[NSString lengthOfBytesUsingEncoding:]: what macOS 27.3.1 answers.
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
            CHECK([receiver lengthOfBytesUsingEncoding:0] == 11);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([receiver lengthOfBytesUsingEncoding:0] == 10);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([receiver lengthOfBytesUsingEncoding:0] == 24);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

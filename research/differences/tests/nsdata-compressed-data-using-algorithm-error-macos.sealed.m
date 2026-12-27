// CFLAGS: -framework Foundation
// -[NSData compressedDataUsingAlgorithm:error:]: what macOS 27.3.1 answers.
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
            NSData *receiver = [NSData dataWithBytes:"Hello\0World" length:11];
            NSError *error = nil;
            __typeof__([receiver compressedDataUsingAlgorithm:4 error:&error]) answer = [receiver compressedDataUsingAlgorithm:4 error:&error];
            CHECK([answer isEqual: [NSData dataWithBytes: "\x0b\x05\x80\x48\x65\x6c\x6c\x6f\x00\x57\x6f\x72\x6c\x64\x03" length: 15]]);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSData *receiver = [NSData dataWithBytes:"\xff\xfe\x41\x00" length:4];
            NSError *error = nil;
            __typeof__([receiver compressedDataUsingAlgorithm:4 error:&error]) answer = [receiver compressedDataUsingAlgorithm:4 error:&error];
            CHECK([answer isEqual: [NSData dataWithBytes: "\x8b\x01\x80\xff\xfe\x41\x00\x03" length: 8]]);
            CHECK(error == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// CFLAGS: -framework Foundation
// -[NSData decompressedDataUsingAlgorithm:error:]: what macOS 27.3.1 answers.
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
            NSData *receiver = [NSData data];
            NSError *error = nil;
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver decompressedDataUsingAlgorithm:-1 error:&error]);
        }
        @autoreleasepool {
            NSData *receiver = [NSData dataWithBytes:"Hello\0World" length:11];
            NSError *error = nil;
            __typeof__([receiver decompressedDataUsingAlgorithm:4 error:&error]) answer = [receiver decompressedDataUsingAlgorithm:4 error:&error];
            CHECK(answer == nil);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 5377);
        }
        @autoreleasepool {
            NSData *receiver = [NSData dataWithBytes:"Hello\0World" length:11];
            NSError *error = nil;
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver decompressedDataUsingAlgorithm:-1 error:&error]);
        }
        @autoreleasepool {
            NSData *receiver = [NSData dataWithBytes:"\xff\xfe\x41\x00" length:4];
            NSError *error = nil;
            __typeof__([receiver decompressedDataUsingAlgorithm:3 error:&error]) answer = [receiver decompressedDataUsingAlgorithm:3 error:&error];
            CHECK(answer == nil);
            CHECK([[error domain] isEqual: @"NSCocoaErrorDomain"] && [error code] == 5377);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

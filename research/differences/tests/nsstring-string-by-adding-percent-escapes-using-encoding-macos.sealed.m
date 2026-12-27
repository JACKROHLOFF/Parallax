// CFLAGS: -framework Foundation
// -[NSString stringByAddingPercentEscapesUsingEncoding:]: what macOS 27.3.1 answers.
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
            CHECK([[receiver stringByAddingPercentEscapesUsingEncoding:3] isEqual: @"Hello%20World"]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([[receiver stringByAddingPercentEscapesUsingEncoding:0] isEqual: @"line%20one%0Aline%20two%0D%0Athree"]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([[receiver stringByAddingPercentEscapesUsingEncoding:3] isEqual: @"line%20one%0Aline%20two%0D%0Athree"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

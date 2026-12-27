// CFLAGS: -framework Foundation
// -[NSString stringByAppendingPathExtension:]: what macOS 27.3.1 answers.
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
            CHECK([receiver stringByAppendingPathExtension:@"World"] == nil);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK([receiver stringByAppendingPathExtension:@"length"] == nil);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([[receiver stringByAppendingPathExtension:@""] isEqual: @"  42.5abc "]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK([[receiver stringByAppendingPathExtension:@"a"] isEqual: @"  42.5abc .a"]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([[receiver stringByAppendingPathExtension:@"a"] isEqual: @"~/x/y/../z.tar.gz.a"]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK([[receiver stringByAppendingPathExtension:@"length"] isEqual: @"~/x/y/../z.tar.gz.length"]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK([[receiver stringByAppendingPathExtension:@""] isEqual: @"line one\nline two\r\nthree"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

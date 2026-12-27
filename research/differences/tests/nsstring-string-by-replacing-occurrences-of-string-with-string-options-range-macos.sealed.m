// CFLAGS: -framework Foundation
// -[NSString stringByReplacingOccurrencesOfString:withString:options:range:]: what macOS 27.3.1 answers.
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
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"" withString:@"Hello" options:3 range:NSMakeRange(1, 4)]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"World" withString:@"Hello" options:3 range:NSMakeRange(0, 3)]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:2 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"x/y.txt" options:2 range:NSMakeRange(0, 3)]);
        }
        @autoreleasepool {
            NSString *receiver = @"";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"World" withString:@"World" options:2 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"Hello World";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"length" withString:@"Hello" options:3 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:2 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"a/b/c.txt";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"" withString:@"" options:4 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:1 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"  42.5abc ";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"Hello" withString:@"length" options:4 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:0 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = [NSString stringWithUTF8String:"\xc3\xa4\xc3\xb6 \xe6\x97\xa5\xe6\x9c\xac \xf0\x9f\x91\xa9\xe2\x80\x8d\xf0\x9f\x91\xa7"];
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"length" withString:@"length" options:3 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"~/x//y/../z.tar.gz";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"x/y.txt" withString:@"Hello" options:3 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"Hello" options:0 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"length" withString:@"Hello" options:3 range:NSMakeRange(NSNotFound, 0)]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:[NSString stringWithUTF8String:"\xc3\xa4\xf0\x9f\x91\xa7"] withString:@"Hello" options:4 range:NSMakeRange(2, 1000)]);
        }
        @autoreleasepool {
            NSString *receiver = @"line one\nline two\r\nthree";
            CHECK_RAISES(@"NSInvalidArgumentException", [receiver stringByReplacingOccurrencesOfString:@"a" withString:@"" options:2 range:NSMakeRange(2, 1000)]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

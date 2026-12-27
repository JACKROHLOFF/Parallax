// CFLAGS: -framework Foundation
// -[NSURLComponents setEncodedHost:]: what macOS 27.3.1 answers.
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
            NSURLComponents *receiver = [NSURLComponents componentsWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=#frag"];
            [receiver setEncodedHost:@"Hello"];
            CHECK([[receiver host] isEqual: @"Hello"]);
            CHECK([[receiver percentEncodedHost] isEqual: @"Hello"]);
            CHECK(NSEqualRanges([receiver rangeOfFragment], NSMakeRange(46, 4)));
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(16, 5)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(26, 12)));
            CHECK(NSEqualRanges([receiver rangeOfPort], NSMakeRange(22, 4)));
            CHECK(NSEqualRanges([receiver rangeOfQuery], NSMakeRange(39, 6)));
            CHECK([[receiver string] isEqual: @"https://user:pw@Hello:8080/a/b%20c.txt?q=1&r=#frag"]);
        }
        @autoreleasepool {
            NSURLComponents *receiver = [NSURLComponents componentsWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=#frag"];
            [receiver setEncodedHost:@"length"];
            CHECK([[receiver host] isEqual: @"length"]);
            CHECK([[receiver percentEncodedHost] isEqual: @"length"]);
            CHECK(NSEqualRanges([receiver rangeOfFragment], NSMakeRange(47, 4)));
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(16, 6)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(27, 12)));
            CHECK(NSEqualRanges([receiver rangeOfPort], NSMakeRange(23, 4)));
            CHECK(NSEqualRanges([receiver rangeOfQuery], NSMakeRange(40, 6)));
            CHECK([[receiver string] isEqual: @"https://user:pw@length:8080/a/b%20c.txt?q=1&r=#frag"]);
        }
        @autoreleasepool {
            NSURLComponents *receiver = [[[NSURLComponents alloc] init] autorelease];
            [receiver setEncodedHost:@""];
            CHECK([[receiver host] isEqual: @""]);
            CHECK([[receiver percentEncodedHost] isEqual: @""]);
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(2, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(2, 0)));
            CHECK([[receiver string] isEqual: @"//"]);
        }
        @autoreleasepool {
            NSURLComponents *receiver = [[[NSURLComponents alloc] init] autorelease];
            [receiver setEncodedHost:@"a"];
            CHECK([[receiver host] isEqual: @"a"]);
            CHECK([[receiver percentEncodedHost] isEqual: @"a"]);
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(2, 1)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(3, 0)));
            CHECK([[receiver string] isEqual: @"//a"]);
        }
        @autoreleasepool {
            NSURLComponents *receiver = [[[NSURLComponents alloc] init] autorelease];
            [receiver setEncodedHost:@"World"];
            CHECK([[receiver host] isEqual: @"World"]);
            CHECK([[receiver percentEncodedHost] isEqual: @"World"]);
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(2, 5)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(7, 0)));
            CHECK([[receiver string] isEqual: @"//World"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

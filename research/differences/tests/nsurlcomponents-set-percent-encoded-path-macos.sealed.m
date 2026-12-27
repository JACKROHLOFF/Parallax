// CFLAGS: -framework Foundation
// -[NSURLComponents setPercentEncodedPath:]: what macOS 27.3.1 answers.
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
            [receiver setPercentEncodedPath:@"a"];
            CHECK([[receiver path] isEqual: @"a"]);
            CHECK([[receiver percentEncodedPath] isEqual: @"a"]);
            CHECK(NSEqualRanges([receiver rangeOfFragment], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPassword], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPort], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfQuery], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfScheme], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfUser], NSMakeRange(NSNotFound, 0)));
            CHECK([receiver string] == nil);
        }
        @autoreleasepool {
            NSURLComponents *receiver = [NSURLComponents componentsWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=#frag"];
            [receiver setPercentEncodedPath:@"length"];
            CHECK([[receiver path] isEqual: @"length"]);
            CHECK([[receiver percentEncodedPath] isEqual: @"length"]);
            CHECK(NSEqualRanges([receiver rangeOfFragment], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfHost], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPassword], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPath], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfPort], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfQuery], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfScheme], NSMakeRange(NSNotFound, 0)));
            CHECK(NSEqualRanges([receiver rangeOfUser], NSMakeRange(NSNotFound, 0)));
            CHECK([receiver string] == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// CFLAGS: -framework Foundation
// -[NSXMLDocument objectByApplyingXSLT:arguments:error:]: what macOS 27.3.1 answers.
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
            NSXMLDocument *receiver = [[[NSClassFromString(@"NSXMLDocument") alloc] init] autorelease];
            NSError *error = nil;
            __typeof__([receiver objectByApplyingXSLT:[NSData dataWithBytes:"abc" length:3] arguments:[NSDictionary dictionary] error:&error]) answer = [receiver objectByApplyingXSLT:[NSData dataWithBytes:"abc" length:3] arguments:[NSDictionary dictionary] error:&error];
            CHECK(answer == nil);
            CHECK(error == nil);
        }
        @autoreleasepool {
            NSXMLDocument *receiver = [[[NSClassFromString(@"NSXMLDocument") alloc] init] autorelease];
            NSError *error = nil;
            __typeof__([receiver objectByApplyingXSLT:[NSData data] arguments:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error]) answer = [receiver objectByApplyingXSLT:[NSData data] arguments:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"] error:&error];
            CHECK(answer == nil);
            CHECK(error == nil);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

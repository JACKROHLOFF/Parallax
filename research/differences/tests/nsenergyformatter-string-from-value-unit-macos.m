// CFLAGS: -framework Foundation
// -[NSEnergyFormatter stringFromValue:unit:]: what macOS 27.3.1 answers.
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
            NSEnergyFormatter *receiver = [[[NSClassFromString(@"NSEnergyFormatter") alloc] init] autorelease];
            CHECK([[receiver stringFromValue:0 unit:0] isEqual: @"0 G"]);
        }
        @autoreleasepool {
            NSEnergyFormatter *receiver = [[[NSClassFromString(@"NSEnergyFormatter") alloc] init] autorelease];
            CHECK([[receiver stringFromValue:1 unit:2] isEqual: @"1 G"]);
        }
        @autoreleasepool {
            NSEnergyFormatter *receiver = [[[NSClassFromString(@"NSEnergyFormatter") alloc] init] autorelease];
            CHECK([[receiver stringFromValue:-0.75 unit:3] isEqual: @"-0.75 G"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

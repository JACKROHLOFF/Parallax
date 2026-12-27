// CFLAGS: -framework Foundation
// +[NSLinguisticTagger availableTagSchemesForUnit:language:]: what macOS 27.3.1 answers.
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
            CHECK([[NSLinguisticTagger availableTagSchemesForUnit:0 language:@"Hello"] isEqual: [NSArray arrayWithObjects: @"Language", @"Script", @"TokenType", nil]]);
        }
        @autoreleasepool {
            CHECK([[NSLinguisticTagger availableTagSchemesForUnit:2 language:@"Hello"] isEqual: [NSArray arrayWithObjects: @"Language", @"Script", nil]]);
        }
        @autoreleasepool {
            CHECK([[NSLinguisticTagger availableTagSchemesForUnit:-1 language:@"Hello"] isEqual: [NSArray arrayWithObjects: @"Language", @"Script", nil]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

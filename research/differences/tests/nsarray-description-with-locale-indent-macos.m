// CFLAGS: -framework Foundation
// -[NSArray descriptionWithLocale:indent:]: what macOS 27.3.1 answers.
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
            NSArray *receiver = [NSArray arrayWithObjects:@"b", @"a", @"c", nil];
            CHECK([[receiver descriptionWithLocale:[NSNumber numberWithInt:7] indent:2] isEqual: @"        (\n            b,\n            a,\n            c\n        )"]);
        }
        @autoreleasepool {
            NSArray *receiver = [NSArray arrayWithObjects:[NSNumber numberWithInt:3], [NSNumber numberWithInt:1], [NSNumber numberWithInt:2], nil];
            CHECK([[receiver descriptionWithLocale:@"Hello" indent:0] isEqual: @"(\n    3,\n    1,\n    2\n)"]);
        }
        @autoreleasepool {
            NSArray *receiver = [NSArray arrayWithObjects:[NSNumber numberWithInt:3], [NSNumber numberWithInt:1], [NSNumber numberWithInt:2], nil];
            CHECK([[receiver descriptionWithLocale:@"Hello" indent:2] isEqual: @"        (\n            3,\n            1,\n            2\n        )"]);
        }
        @autoreleasepool {
            NSArray *receiver = [NSArray arrayWithObjects:@"x", [NSArray arrayWithObject:@"y"], [NSNull null], nil];
            CHECK([[receiver descriptionWithLocale:[NSNumber numberWithInt:7] indent:2] isEqual: @"        (\n            x,\n                        (\n                y\n            ),\n            \"<null>\"\n        )"]);
        }
        @autoreleasepool {
            NSArray *receiver = [NSArray arrayWithObjects:@"x", [NSArray arrayWithObject:@"y"], [NSNull null], nil];
            CHECK([[receiver descriptionWithLocale:[NSArray arrayWithObject:@"a"] indent:0] isEqual: @"(\n    x,\n        (\n        y\n    ),\n    \"<null>\"\n)"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

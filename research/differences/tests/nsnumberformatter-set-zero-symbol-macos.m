// CFLAGS: -framework Foundation
// -[NSNumberFormatter setZeroSymbol:]: what macOS 27.3.1 answers.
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

static NSNumberFormatter *numberFormatter(NSString *l, int style) { NSNumberFormatter *f = [[[NSNumberFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setNumberStyle:(NSNumberFormatterStyle)style]; return f; }

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setZeroSymbol:@"a"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;a;#,##0.00\302\240\302\244"]]);
            CHECK([[receiver zeroSymbol] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setZeroSymbol:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0%;a;#,##0%"]);
            CHECK([[receiver zeroSymbol] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setZeroSymbol:@"Hello"];
            CHECK([[receiver format] isEqual: @"(null);Hello;(null)"]);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setZeroSymbol:@""];
            CHECK([[receiver format] isEqual: @"(null);;(null)"]);
            CHECK([[receiver zeroSymbol] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setZeroSymbol:@"World"];
            CHECK([[receiver format] isEqual: @"(null);World;(null)"]);
            CHECK([[receiver zeroSymbol] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setZeroSymbol:@"Hello"];
            CHECK([[receiver format] isEqual: @"#########################################0;Hello;#########################################0"]);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setZeroSymbol:@""];
            CHECK([[receiver format] isEqual: @"#########################################0;;#########################################0"]);
            CHECK([[receiver zeroSymbol] isEqual: @""]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

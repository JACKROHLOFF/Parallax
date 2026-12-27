// CFLAGS: -framework Foundation
// -[NSNumberFormatter setCurrencySymbol:]: what macOS 27.3.1 answers.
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
            [receiver setCurrencySymbol:@"Hello"];
            CHECK([[receiver currencySymbol] isEqual: @"Hello"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240Hello;#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeSuffix] isEqual: [NSString stringWithUTF8String: "\302\240Hello"]]);
            CHECK([[receiver positiveSuffix] isEqual: [NSString stringWithUTF8String: "\302\240Hello"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencySymbol:@"a"];
            CHECK([[receiver currencySymbol] isEqual: @"a"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240a;#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeSuffix] isEqual: [NSString stringWithUTF8String: "\302\240a"]]);
            CHECK([[receiver positiveSuffix] isEqual: [NSString stringWithUTF8String: "\302\240a"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencySymbol:@"Hello"];
            CHECK([[receiver currencySymbol] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencySymbol:@"length"];
            CHECK([[receiver currencySymbol] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencySymbol:@"World"];
            CHECK([[receiver currencySymbol] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencySymbol:@"length"];
            CHECK([[receiver currencySymbol] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencySymbol:@"a"];
            CHECK([[receiver currencySymbol] isEqual: @"a"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

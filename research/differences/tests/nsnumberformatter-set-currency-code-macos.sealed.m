// CFLAGS: -framework Foundation
// -[NSNumberFormatter setCurrencyCode:]: what macOS 27.3.1 answers.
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
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setCurrencyCode:@"Hello"];
            CHECK([[receiver currencyCode] isEqual: @"Hello"]);
            CHECK([[receiver currencySymbol] isEqual: @"HEL"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"HEL"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setCurrencyCode:@""];
            CHECK([[receiver currencyCode] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setCurrencyCode:@"World"];
            CHECK([[receiver currencyCode] isEqual: @"World"]);
            CHECK([[receiver currencySymbol] isEqual: @"WOR"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"WOR"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setCurrencyCode:@"length"];
            CHECK([[receiver currencyCode] isEqual: @"length"]);
            CHECK([[receiver currencySymbol] isEqual: @"LEN"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"LEN"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyCode:@""];
            CHECK([[receiver currencyCode] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyCode:@"a"];
            CHECK([[receiver currencyCode] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyCode:@"World"];
            CHECK([[receiver currencyCode] isEqual: @"World"]);
            CHECK([[receiver currencySymbol] isEqual: @"WOR"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240WOR;#,##0.00\302\240\302\244"]]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"WOR"]);
            CHECK([[receiver negativeSuffix] isEqual: [NSString stringWithUTF8String: "\302\240WOR"]]);
            CHECK([[receiver positiveSuffix] isEqual: [NSString stringWithUTF8String: "\302\240WOR"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyCode:@"length"];
            CHECK([[receiver currencyCode] isEqual: @"length"]);
            CHECK([[receiver currencySymbol] isEqual: @"LEN"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240LEN;#,##0.00\302\240\302\244"]]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"LEN"]);
            CHECK([[receiver negativeSuffix] isEqual: [NSString stringWithUTF8String: "\302\240LEN"]]);
            CHECK([[receiver positiveSuffix] isEqual: [NSString stringWithUTF8String: "\302\240LEN"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencyCode:@"Hello"];
            CHECK([[receiver currencyCode] isEqual: @"Hello"]);
            CHECK([[receiver currencySymbol] isEqual: @"HEL"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"HEL"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencyCode:@""];
            CHECK([[receiver currencyCode] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencyCode:@"a"];
            CHECK([[receiver currencyCode] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setCurrencyCode:@"length"];
            CHECK([[receiver currencyCode] isEqual: @"length"]);
            CHECK([[receiver currencySymbol] isEqual: @"LEN"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"LEN"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyCode:@"Hello"];
            CHECK([[receiver currencyCode] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyCode:@"a"];
            CHECK([[receiver currencyCode] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyCode:@"World"];
            CHECK([[receiver currencyCode] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyCode:@"length"];
            CHECK([[receiver currencyCode] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencyCode:@"Hello"];
            CHECK([[receiver currencyCode] isEqual: @"Hello"]);
            CHECK([[receiver currencySymbol] isEqual: @"HEL"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"HEL"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencyCode:@""];
            CHECK([[receiver currencyCode] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencyCode:@"a"];
            CHECK([[receiver currencyCode] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencyCode:@"World"];
            CHECK([[receiver currencyCode] isEqual: @"World"]);
            CHECK([[receiver currencySymbol] isEqual: @"WOR"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"WOR"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setCurrencyCode:@"length"];
            CHECK([[receiver currencyCode] isEqual: @"length"]);
            CHECK([[receiver currencySymbol] isEqual: @"LEN"]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"LEN"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

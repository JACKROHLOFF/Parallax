// CFLAGS: -framework Foundation
// -[NSNumberFormatter setCurrencyDecimalSeparator:]: what macOS 27.3.1 answers.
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
            [receiver setCurrencyDecimalSeparator:@"Hello"];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"Hello"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0Hello00\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyDecimalSeparator:@""];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @""]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;000\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyDecimalSeparator:@"a"];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"a"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0a00\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setCurrencyDecimalSeparator:@"World"];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"World"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0World00\302\240\342\202\254;#,##0.00\302\240\302\244"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyDecimalSeparator:@"Hello"];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setCurrencyDecimalSeparator:@"length"];
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

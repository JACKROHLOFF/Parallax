// CFLAGS: -framework Foundation
// -[NSNumberFormatter setLocale:]: what macOS 27.3.1 answers.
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
            [receiver setLocale:[NSLocale localeWithLocaleIdentifier:@"fr_FR"]];
            CHECK([[receiver currencyCode] isEqual: @"EUR"]);
            CHECK([[receiver currencyDecimalSeparator] isEqual: @","]);
            CHECK([[receiver currencyGroupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver currencySymbol] isEqual: [NSString stringWithUTF8String: "\342\202\254"]]);
            CHECK([[receiver decimalSeparator] isEqual: @","]);
            CHECK([[receiver groupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"EUR"]);
            CHECK([[receiver thousandSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setLocale:[NSLocale localeWithLocaleIdentifier:@"fr_FR"]];
            CHECK([[receiver currencyGroupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver groupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver thousandSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setLocale:[NSLocale localeWithLocaleIdentifier:@"fr_FR"]];
            CHECK([[receiver currencyCode] isEqual: @"EUR"]);
            CHECK([[receiver currencyDecimalSeparator] isEqual: @","]);
            CHECK([[receiver currencyGroupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver currencySymbol] isEqual: [NSString stringWithUTF8String: "\342\202\254"]]);
            CHECK([[receiver decimalSeparator] isEqual: @","]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0\302\240%;0\302\240%;#,##0\302\240%"]]);
            CHECK([[receiver groupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"EUR"]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "#,##0\302\240%"]]);
            CHECK([[receiver negativeSuffix] isEqual: [NSString stringWithUTF8String: "\302\240%"]]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "#,##0\302\240%"]]);
            CHECK([[receiver positiveSuffix] isEqual: [NSString stringWithUTF8String: "\302\240%"]]);
            CHECK([[receiver thousandSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setLocale:[NSLocale localeWithLocaleIdentifier:@"fr_FR"]];
            CHECK([[receiver currencyCode] isEqual: @"EUR"]);
            CHECK([[receiver currencyDecimalSeparator] isEqual: @","]);
            CHECK([[receiver currencyGroupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver currencySymbol] isEqual: [NSString stringWithUTF8String: "\342\202\254"]]);
            CHECK([[receiver decimalSeparator] isEqual: @","]);
            CHECK([[receiver groupingSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"EUR"]);
            CHECK([[receiver thousandSeparator] isEqual: [NSString stringWithUTF8String: "\342\200\257"]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

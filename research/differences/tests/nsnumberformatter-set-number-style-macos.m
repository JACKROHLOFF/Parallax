// CFLAGS: -framework Foundation
// -[NSNumberFormatter setNumberStyle:]: what macOS 27.3.1 answers.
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
            [receiver setNumberStyle:1];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;#,##0.###"]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver minimumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([receiver numberStyle] == 1);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNumberStyle:-1];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;#,##0.###"]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver multiplier] == nil);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([receiver numberStyle] == 18446744073709551615ULL);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNumberStyle:1];
            CHECK([[receiver currencyCode] isEqual: @"USD"]);
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"."]);
            CHECK([[receiver currencyGroupingSeparator] isEqual: @","]);
            CHECK([[receiver currencySymbol] isEqual: @"$"]);
            CHECK([[receiver decimalSeparator] isEqual: @"."]);
            CHECK([[receiver exponentSymbol] isEqual: @"E"]);
            CHECK([[receiver format] isEqual: @"#,##0.###;0;#,##0.###"]);
            CHECK([receiver formatWidth] == 18446744073709551615ULL);
            CHECK([[receiver groupingSeparator] isEqual: @","]);
            CHECK([receiver groupingSize] == 3);
            CHECK([receiver hasThousandSeparators] == 1);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"USD"]);
            CHECK([receiver maximumFractionDigits] == 3);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([receiver maximumSignificantDigits] == 18446744073709551615ULL);
            CHECK([receiver minimumGroupingDigits] == 1);
            CHECK([receiver minimumIntegerDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 18446744073709551615ULL);
            CHECK([[receiver minusSign] isEqual: @"-"]);
            CHECK([[receiver negativeFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver negativePrefix] isEqual: @"-"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver notANumberSymbol] isEqual: @"NaN"]);
            CHECK([receiver numberStyle] == 1);
            CHECK([[receiver paddingCharacter] isEqual: @" "]);
            CHECK([[receiver perMillSymbol] isEqual: [NSString stringWithUTF8String: "\342\200\260"]]);
            CHECK([[receiver percentSymbol] isEqual: @"%"]);
            CHECK([[receiver plusSign] isEqual: @"+"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###"]);
            CHECK([[receiver positivePrefix] isEqual: @""]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([[receiver roundingIncrement] doubleValue] == 0);
            CHECK([receiver roundingMode] == 4);
            CHECK([[receiver thousandSeparator] isEqual: @","]);
            CHECK([receiver usesGroupingSeparator] == 1);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNumberStyle:2];
            CHECK([[receiver currencyCode] isEqual: @"USD"]);
            CHECK([[receiver currencyDecimalSeparator] isEqual: @"."]);
            CHECK([[receiver currencyGroupingSeparator] isEqual: @","]);
            CHECK([[receiver currencySymbol] isEqual: @"$"]);
            CHECK([[receiver decimalSeparator] isEqual: @"."]);
            CHECK([[receiver exponentSymbol] isEqual: @"E"]);
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "\302\244#,##0.00;$0.00;\302\244#,##0.00"]]);
            CHECK([receiver formatWidth] == 18446744073709551615ULL);
            CHECK([[receiver groupingSeparator] isEqual: @","]);
            CHECK([receiver groupingSize] == 3);
            CHECK([receiver hasThousandSeparators] == 1);
            CHECK([[receiver internationalCurrencySymbol] isEqual: @"USD"]);
            CHECK([receiver maximumFractionDigits] == 2);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([receiver maximumSignificantDigits] == 18446744073709551615ULL);
            CHECK([receiver minimumFractionDigits] == 2);
            CHECK([receiver minimumGroupingDigits] == 1);
            CHECK([receiver minimumIntegerDigits] == 1);
            CHECK([receiver minimumSignificantDigits] == 18446744073709551615ULL);
            CHECK([[receiver minusSign] isEqual: @"-"]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "\302\244#,##0.00"]]);
            CHECK([[receiver negativePrefix] isEqual: @"-$"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver notANumberSymbol] isEqual: @"NaN"]);
            CHECK([receiver numberStyle] == 2);
            CHECK([[receiver paddingCharacter] isEqual: @" "]);
            CHECK([[receiver perMillSymbol] isEqual: [NSString stringWithUTF8String: "\342\200\260"]]);
            CHECK([[receiver percentSymbol] isEqual: @"%"]);
            CHECK([[receiver plusSign] isEqual: @"+"]);
            CHECK([[receiver positiveFormat] isEqual: [NSString stringWithUTF8String: "\302\244#,##0.00"]]);
            CHECK([[receiver positivePrefix] isEqual: @"$"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([[receiver roundingIncrement] doubleValue] == 0);
            CHECK([receiver roundingMode] == 4);
            CHECK([[receiver thousandSeparator] isEqual: @","]);
            CHECK([receiver usesGroupingSeparator] == 1);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

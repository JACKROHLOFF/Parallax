// CFLAGS: -framework Foundation
// -[NSNumberFormatter setFormat:]: what macOS 27.3.1 answers.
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
            [receiver setFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello;Hello0;-Hello"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"-Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"-Hello"]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setFormat:@""];
            CHECK([[receiver format] isEqual: @";0;-"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([receiver minimumGroupingDigits] == -1);
            CHECK([[receiver negativeFormat] isEqual: @"-"]);
            CHECK([[receiver positiveFormat] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setFormat:@"World"];
            CHECK([[receiver format] isEqual: @"World;World0;-World"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"-World"]);
            CHECK([[receiver negativePrefix] isEqual: @"-World"]);
            CHECK([[receiver positiveFormat] isEqual: @"World"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"World0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setFormat:@"length"];
            CHECK([[receiver format] isEqual: @"length;length0;-length"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"-length"]);
            CHECK([[receiver negativePrefix] isEqual: @"-length"]);
            CHECK([[receiver positiveFormat] isEqual: @"length"]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"length0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello;Hello0;-Hello"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([receiver minimumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"-Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"-Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setFormat:@""];
            CHECK([[receiver format] isEqual: @";0;-"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([receiver minimumFractionDigits] == 0);
            CHECK([receiver minimumGroupingDigits] == -1);
            CHECK([[receiver negativeFormat] isEqual: @"-"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @""]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setFormat:@"World"];
            CHECK([[receiver format] isEqual: @"World;World0;-World"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver maximumFractionDigits] == 0);
            CHECK([receiver minimumFractionDigits] == 0);
            CHECK([[receiver negativeFormat] isEqual: @"-World"]);
            CHECK([[receiver negativePrefix] isEqual: @"-World"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"World"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"World0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello;Hello0;-Hello"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver multiplier] == nil);
            CHECK([[receiver negativeFormat] isEqual: @"-Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"-Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setFormat:@""];
            CHECK([[receiver format] isEqual: @";0;-"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver minimumGroupingDigits] == -1);
            CHECK([receiver multiplier] == nil);
            CHECK([[receiver negativeFormat] isEqual: @"-"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @""]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setFormat:@"a"];
            CHECK([[receiver format] isEqual: @"a;a0;-a"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver multiplier] == nil);
            CHECK([[receiver negativeFormat] isEqual: @"-a"]);
            CHECK([[receiver negativePrefix] isEqual: @"-a"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"a"]);
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"a0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setFormat:@"World"];
            CHECK([[receiver format] isEqual: @"World;World0;-World"]);
            CHECK([receiver groupingSize] == 0);
            CHECK([receiver hasThousandSeparators] == 0);
            CHECK([receiver multiplier] == nil);
            CHECK([[receiver negativeFormat] isEqual: @"-World"]);
            CHECK([[receiver negativePrefix] isEqual: @"-World"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
            CHECK([[receiver positiveFormat] isEqual: @"World"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
            CHECK([receiver usesGroupingSeparator] == 0);
            CHECK([[receiver zeroSymbol] isEqual: @"World0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello;zero point zero;-Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"-Hello"]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello"]);
            CHECK([[receiver zeroSymbol] isEqual: @"zero point zero"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setFormat:@""];
            CHECK([[receiver format] isEqual: @";zero point zero;-"]);
            CHECK([[receiver negativeFormat] isEqual: @"-"]);
            CHECK([[receiver positiveFormat] isEqual: @""]);
            CHECK([[receiver zeroSymbol] isEqual: @"zero point zero"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setFormat:@"a"];
            CHECK([[receiver format] isEqual: @"a;zero point zero;-a"]);
            CHECK([[receiver negativeFormat] isEqual: @"-a"]);
            CHECK([[receiver positiveFormat] isEqual: @"a"]);
            CHECK([[receiver zeroSymbol] isEqual: @"zero point zero"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setFormat:@"World"];
            CHECK([[receiver format] isEqual: @"World;zero point zero;-World"]);
            CHECK([[receiver negativeFormat] isEqual: @"-World"]);
            CHECK([[receiver positiveFormat] isEqual: @"World"]);
            CHECK([[receiver zeroSymbol] isEqual: @"zero point zero"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setFormat:@"length"];
            CHECK([[receiver format] isEqual: @"length;zero point zero;-length"]);
            CHECK([[receiver negativeFormat] isEqual: @"-length"]);
            CHECK([[receiver positiveFormat] isEqual: @"length"]);
            CHECK([[receiver zeroSymbol] isEqual: @"zero point zero"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setFormat:@"Hello"];
            CHECK([[receiver format] isEqual: @"Hello;Hello0;-Hello"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"-Hello"]);
            CHECK([[receiver negativePrefix] isEqual: @"-Hello"]);
            CHECK([[receiver positiveFormat] isEqual: @"Hello"]);
            CHECK([[receiver positivePrefix] isEqual: @"Hello"]);
            CHECK([[receiver zeroSymbol] isEqual: @"Hello0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setFormat:@""];
            CHECK([[receiver format] isEqual: @";0;-"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([receiver minimumGroupingDigits] == -1);
            CHECK([[receiver negativeFormat] isEqual: @"-"]);
            CHECK([[receiver positiveFormat] isEqual: @""]);
            CHECK([[receiver zeroSymbol] isEqual: @"0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setFormat:@"a"];
            CHECK([[receiver format] isEqual: @"a;a0;-a"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"-a"]);
            CHECK([[receiver negativePrefix] isEqual: @"-a"]);
            CHECK([[receiver positiveFormat] isEqual: @"a"]);
            CHECK([[receiver positivePrefix] isEqual: @"a"]);
            CHECK([[receiver zeroSymbol] isEqual: @"a0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setFormat:@"World"];
            CHECK([[receiver format] isEqual: @"World;World0;-World"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"-World"]);
            CHECK([[receiver negativePrefix] isEqual: @"-World"]);
            CHECK([[receiver positiveFormat] isEqual: @"World"]);
            CHECK([[receiver positivePrefix] isEqual: @"World"]);
            CHECK([[receiver zeroSymbol] isEqual: @"World0"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setFormat:@"length"];
            CHECK([[receiver format] isEqual: @"length;length0;-length"]);
            CHECK([receiver maximumIntegerDigits] == 2000000000);
            CHECK([[receiver negativeFormat] isEqual: @"-length"]);
            CHECK([[receiver negativePrefix] isEqual: @"-length"]);
            CHECK([[receiver positiveFormat] isEqual: @"length"]);
            CHECK([[receiver positivePrefix] isEqual: @"length"]);
            CHECK([[receiver zeroSymbol] isEqual: @"length0"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// CFLAGS: -framework Foundation
// -[NSNumberFormatter setPositiveSuffix:]: what macOS 27.3.1 answers.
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
            [receiver setPositiveSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0.###Hello;0Hello;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setPositiveSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0.###a;0a;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###a"]);
            CHECK([[receiver positiveSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setPositiveSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0.###World;0World;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###World"]);
            CHECK([[receiver positiveSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setPositiveSuffix:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0.###length;0length;-#,##0.###"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.###length"]);
            CHECK([[receiver positiveSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setPositiveSuffix:@""];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00;0,00;-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setPositiveSuffix:@"World"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00World;0,00World;-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00World"]);
            CHECK([[receiver positiveSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setPositiveSuffix:@"length"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00length;0,00length;-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver negativeFormat] isEqual: [NSString stringWithUTF8String: "-#,##0.00\302\240\302\244"]]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0.00length"]);
            CHECK([[receiver positiveSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositiveSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0Hello;0Hello;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositiveSuffix:@""];
            CHECK([[receiver format] isEqual: @"#,##0;0;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0"]);
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositiveSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0a;0a;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0a"]);
            CHECK([[receiver positiveSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositiveSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0World;0World;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0World"]);
            CHECK([[receiver positiveSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setPositiveSuffix:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0length;0length;-#,##0%"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0%"]);
            CHECK([[receiver positiveFormat] isEqual: @"#,##0length"]);
            CHECK([[receiver positiveSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositiveSuffix:@"Hello"];
            CHECK([[receiver positiveSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositiveSuffix:@""];
            CHECK([[receiver positiveSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositiveSuffix:@"a"];
            CHECK([[receiver positiveSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setPositiveSuffix:@"length"];
            CHECK([[receiver positiveSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositiveSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#########################################0Hello;0Hello;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"#########################################0Hello"]);
            CHECK([[receiver positiveSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositiveSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#########################################0a;0a;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"#########################################0a"]);
            CHECK([[receiver positiveSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setPositiveSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#########################################0World;0World;-#########################################0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0"]);
            CHECK([[receiver positiveFormat] isEqual: @"#########################################0World"]);
            CHECK([[receiver positiveSuffix] isEqual: @"World"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

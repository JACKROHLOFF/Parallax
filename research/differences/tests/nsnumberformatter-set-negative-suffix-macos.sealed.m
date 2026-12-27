// CFLAGS: -framework Foundation
// -[NSNumberFormatter setNegativeSuffix:]: what macOS 27.3.1 answers.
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
            [receiver setNegativeSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;-#,##0.###World"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###World"]);
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativeSuffix:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;-#,##0.###length"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###length"]);
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;-#,##0.00Hello"]]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.00Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeSuffix:@""];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;-#,##0.00"]]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.00"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeSuffix:@"a"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;-#,##0.00a"]]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.00a"]);
            CHECK([[receiver negativeSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeSuffix:@"World"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;-#,##0.00World"]]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.00World"]);
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"de_DE", 2);
            [receiver setNegativeSuffix:@"length"];
            CHECK([[receiver format] isEqual: [NSString stringWithUTF8String: "#,##0.00\302\240\302\244;0,00\302\240\342\202\254;-#,##0.00length"]]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.00length"]);
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;-#,##0Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeSuffix:@""];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;-#,##0"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0"]);
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;-#,##0a"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0a"]);
            CHECK([[receiver negativeSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;-#,##0World"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0World"]);
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 3);
            [receiver setNegativeSuffix:@"length"];
            CHECK([[receiver format] isEqual: @"#,##0%;0%;-#,##0length"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0length"]);
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeSuffix:@"Hello"];
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeSuffix:@""];
            CHECK([[receiver negativeSuffix] isEqual: @""]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeSuffix:@"length"];
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#########################################0;0;-#########################################0Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#########################################0;0;-#########################################0a"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0a"]);
            CHECK([[receiver negativeSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeSuffix:@"World"];
            CHECK([[receiver format] isEqual: @"#########################################0;0;-#########################################0World"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0World"]);
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = [[[NSNumberFormatter alloc] init] autorelease];
            [receiver setNegativeSuffix:@"length"];
            CHECK([[receiver format] isEqual: @"#########################################0;0;-#########################################0length"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#########################################0length"]);
            CHECK([[receiver negativeSuffix] isEqual: @"length"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

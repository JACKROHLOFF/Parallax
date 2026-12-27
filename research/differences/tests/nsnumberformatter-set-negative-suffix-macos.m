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
            [receiver setNegativeSuffix:@"Hello"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;-#,##0.###Hello"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###Hello"]);
            CHECK([[receiver negativeSuffix] isEqual: @"Hello"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 1);
            [receiver setNegativeSuffix:@"a"];
            CHECK([[receiver format] isEqual: @"#,##0.###;0;-#,##0.###a"]);
            CHECK([[receiver negativeFormat] isEqual: @"-#,##0.###a"]);
            CHECK([[receiver negativeSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeSuffix:@"a"];
            CHECK([[receiver negativeSuffix] isEqual: @"a"]);
        }
        @autoreleasepool {
            NSNumberFormatter *receiver = numberFormatter(@"en_US", 5);
            [receiver setNegativeSuffix:@"World"];
            CHECK([[receiver negativeSuffix] isEqual: @"World"]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

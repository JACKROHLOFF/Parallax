// CFLAGS: -framework Foundation
// -[NSLocale localizedStringForLocaleIdentifier:]: what macOS 27.3.1 answers.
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

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"en_US"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"Hello"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"en_US"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@""] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"en_US"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"a"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"en_US"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"World"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"en_US"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"length"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"de_DE"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"Hello"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"de_DE"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@""] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"de_DE"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"World"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"ar_EG"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"Hello"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"ar_EG"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@""] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"ar_EG"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"a"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@"ar_EG"];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"World"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@""];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"Hello"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@""];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"a"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@""];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"World"] isEqual: @""]);
        }
        @autoreleasepool {
            NSLocale *receiver = [NSLocale localeWithLocaleIdentifier:@""];
            CHECK([[receiver localizedStringForLocaleIdentifier:@"length"] isEqual: @""]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

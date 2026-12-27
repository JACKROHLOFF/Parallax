// CFLAGS: -framework Foundation
// +[NSXMLNode elementWithName:children:attributes:]: what macOS 27.3.1 answers.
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
#define CHECK_RAISES(which, ...) \
    do { NSString *name = nil; @try { (void)(__VA_ARGS__); } @catch (NSException *e) { name = [e name]; } if (![name isEqual: which]) failed(__LINE__, #__VA_ARGS__ " has to raise " #which, nil); } while (0)

int main(void)
{
    @autoreleasepool {
        @autoreleasepool {
            CHECK_RAISES(@"NSInvalidArgumentException", [NSXMLNode elementWithName:@"Hello" children:[NSArray arrayWithObjects:@"a", @"b", nil] attributes:[NSArray arrayWithObjects:@"a", @"b", nil]]);
        }
        @autoreleasepool {
            CHECK([[NSXMLNode elementWithName:[NSString stringWithUTF8String:"\xc3\xa4\xf0\x9f\x91\xa7"] children:[NSArray array] attributes:[NSArray array]] isKindOfClass: [NSXMLElement class]]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

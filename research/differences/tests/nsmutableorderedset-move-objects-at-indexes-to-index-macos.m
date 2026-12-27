// CFLAGS: -framework Foundation
// -[NSMutableOrderedSet moveObjectsAtIndexes:toIndex:]: what macOS 27.3.1 answers.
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
            NSMutableOrderedSet *receiver = [NSMutableOrderedSet orderedSetWithObjects:@"b", @"a", @"c", nil];
            [receiver moveObjectsAtIndexes:[NSIndexSet indexSetWithIndex:1] toIndex:0];
            CHECK([[receiver array] isEqual: [NSArray arrayWithObjects: @"a", @"b", @"c", nil]]);
        }
        @autoreleasepool {
            NSMutableOrderedSet *receiver = [NSMutableOrderedSet orderedSetWithObjects:@"b", @"a", @"c", nil];
            CHECK_RAISES(@"NSRangeException", [receiver moveObjectsAtIndexes:[NSIndexSet indexSetWithIndexesInRange:NSMakeRange(0, 9)] toIndex:2]);
        }
        @autoreleasepool {
            NSMutableOrderedSet *receiver = [NSMutableOrderedSet orderedSetWithObjects:@"b", @"a", @"c", nil];
            CHECK_RAISES(@"NSRangeException", [receiver moveObjectsAtIndexes:[NSIndexSet indexSetWithIndexesInRange:NSMakeRange(0, 9)] toIndex:0]);
        }
    }
    if (failures == 0)
        printf("ok\n");
    return failures != 0;
}

// Which filters have typed properties (<CoreImage/CIFilterBuiltins.h>)? For every built-in filter made by name: its class, whether it answers to a setter and a getter for each of its inputs, under the
// key's name (inputRadius), the short one (radius), or both (+); neither: in brackets. Then the same for the one that the class method makes (+gaussianBlurFilter, +QRCodeGenerator).
// Build: xcrun clang -w -framework Foundation -framework CoreImage core-image-typed.m
#import <CoreImage/CoreImage.h>
#include <stdio.h>
static BOOL has(CIFilter *f, NSString *name) {
    return [f respondsToSelector: NSSelectorFromString([NSString stringWithFormat: @"set%@%@:", [name substringToIndex: 1].uppercaseString, [name substringFromIndex: 1]])] && [f respondsToSelector: NSSelectorFromString(name)];
}
static void say(const char *how, CIFilter *f) {
    if (!f) { printf("  %s: nil\n", how); return; }
    NSMutableArray *out = [NSMutableArray array];
    for (NSString *key in f.inputKeys) {
        NSString *bare = [key hasPrefix: @"input"] ? [key substringFromIndex: 5] : key, *small = [[bare substringToIndex: 1].lowercaseString stringByAppendingString: [bare substringFromIndex: 1]];
        if ([bare isEqual: @"EV"] || [bare hasPrefix: @"GCR"] || [bare hasPrefix: @"UCR"]) small = bare;
        [out addObject: has(f, small) && has(f, key) ? [NSString stringWithFormat: @"%@+%@", key, small] : has(f, small) ? small : has(f, key) ? key : [NSString stringWithFormat: @"(%@)", key]];
    }
    printf("  %s: %s | %s\n", how, NSStringFromClass([f class]).UTF8String, [out componentsJoinedByString: @" "].UTF8String);
}
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        for (NSString *name in [[CIFilter filterNamesInCategory: nil] sortedArrayUsingSelector: @selector(compare:)]) {
            printf("%s\n", name.UTF8String);
            say("by name", [CIFilter filterWithName: name]);
            NSString *bare = [name substringFromIndex: 2], *made = nil;
            for (NSString *one in @[bare, [bare stringByAppendingString: @"Filter"]])
                for (NSString *first in @[one, [[one substringToIndex: 1].lowercaseString stringByAppendingString: [one substringFromIndex: 1]]])
                    if (!made && [CIFilter respondsToSelector: NSSelectorFromString(first)]) made = first;
            if (made) say([@"+" stringByAppendingString: made].UTF8String, [CIFilter performSelector: NSSelectorFromString(made)]);
        }
    }
    return 0;
}

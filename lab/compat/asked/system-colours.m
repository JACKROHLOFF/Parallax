// Asked by the cloud lab, 24 December 2026: every colour that NSColor names, in each appearance. Darling has macOS 27.3.1's light values now (they were
// among the recorded answers); the dark and high-contrast ones are older or guessed.
// Build: clang -framework AppKit system-colours.m -o system-colours (no ARC); run: ./system-colours > system-colours.macos
// Each line: appearance, name, then red green blue alpha in sRGB with four digits, or "pattern", or "none". The last lines: the same for the
// content tint and visual effect colours that depend on the accent colour are left out; the accent colour itself is the first line.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static int order(const void *a, const void *b) { return strcmp(*(char *const *) a, *(char *const *) b); }

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];
    printf("# macOS %s\n", [[[NSProcessInfo processInfo] operatingSystemVersionString] UTF8String]);
    unsigned int count = 0, kept = 0;
    Method *methods = class_copyMethodList(object_getClass([NSColor class]), &count);
    char **names = calloc(count + 1, sizeof(char *));
    // Class methods without arguments whose public names end in Color
    for (unsigned int i = 0; i < count; i++) {
        const char *name = sel_getName(method_getName(methods[i]));
        size_t length = strlen(name);
        if (name[0] != '_' && length > 5 && strcmp(name + length - 5, "Color") == 0 && method_copyReturnType(methods[i])[0] == '@')
            names[kept++] = strdup(name);
    }
    qsort(names, kept, sizeof(char *), order);
    NSArray *appearances = @[ NSAppearanceNameAqua, NSAppearanceNameDarkAqua, NSAppearanceNameAccessibilityHighContrastAqua, NSAppearanceNameAccessibilityHighContrastDarkAqua ];
    for (NSAppearanceName each in appearances) {
        [[NSAppearance appearanceNamed: each] performAsCurrentDrawingAppearance: ^{
            for (unsigned int i = 0; i < kept; i++) {
                NSColor *colour = nil;
                @try { colour = [NSColor performSelector: sel_registerName(names[i])]; } @catch (id e) { }
                if (![colour isKindOfClass: [NSColor class]]) { printf("%s\t%s\tnone\n", [each UTF8String], names[i]); continue; }
                if ([colour type] == NSColorTypePattern) { printf("%s\t%s\tpattern\n", [each UTF8String], names[i]); continue; }
                NSColor *rgb = [colour colorUsingColorSpace: [NSColorSpace sRGBColorSpace]];
                if (rgb == nil) { printf("%s\t%s\tpattern\n", [each UTF8String], names[i]); continue; }
                printf("%s\t%s\t%.4f %.4f %.4f %.4f\n", [each UTF8String], names[i], [rgb redComponent], [rgb greenComponent], [rgb blueComponent], [rgb alphaComponent]);
            }
        }];
    }
    [pool release];
    return 0;
}

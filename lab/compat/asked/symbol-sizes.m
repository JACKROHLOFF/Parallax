// Asked by the cloud lab, 24 December 2026: how large is each system symbol? Darling draws every name now (SystemSymbols/open), but all in one
// square of the same size, so toolbars, buttons and lists that lay themselves out by the image's size are off by a few points.
// Only the numbers that the public interface gives are written down, not the pictures.
// Build: clang -framework AppKit symbol-sizes.m -o symbol-sizes (no ARC); run: ./symbol-sizes names.txt > symbol-sizes.tsv
// names.txt: src/external/cocotron/AppKit/SystemSymbols/open/names.txt of the Darling source (every name that there is).
// Each line: name, then for each configuration width, height, and the alignment rectangle's x, y, width, height; "nil" for a name that this macOS doesn't have.
// The configurations: none; 13 points regular with scale small, medium, large; 13 points bold medium; 26 points regular medium.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(int argc, char **argv) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];
    NSString *list = [NSString stringWithContentsOfFile: [NSString stringWithUTF8String: argc > 1 ? argv[1] : "names.txt"] encoding: NSUTF8StringEncoding error: NULL];
    if (list == nil) {
        fprintf(stderr, "no list of names\n");
        return 1;
    }
    NSArray *configurations = @[ [NSNull null],
        [NSImageSymbolConfiguration configurationWithPointSize: 13 weight: NSFontWeightRegular scale: NSImageSymbolScaleSmall],
        [NSImageSymbolConfiguration configurationWithPointSize: 13 weight: NSFontWeightRegular scale: NSImageSymbolScaleMedium],
        [NSImageSymbolConfiguration configurationWithPointSize: 13 weight: NSFontWeightRegular scale: NSImageSymbolScaleLarge],
        [NSImageSymbolConfiguration configurationWithPointSize: 13 weight: NSFontWeightBold scale: NSImageSymbolScaleMedium],
        [NSImageSymbolConfiguration configurationWithPointSize: 26 weight: NSFontWeightRegular scale: NSImageSymbolScaleMedium] ];
    for (NSString *name in [list componentsSeparatedByCharactersInSet: [NSCharacterSet whitespaceAndNewlineCharacterSet]]) {
        if ([name length] == 0)
            continue;
        NSAutoreleasePool *inner = [[NSAutoreleasePool alloc] init];
        NSImage *image = [NSImage imageWithSystemSymbolName: name accessibilityDescription: nil];
        printf("%s", [name UTF8String]);
        if (image == nil)
            printf("\tnil");
        else
            for (id configuration in configurations) {
                NSImage *one = configuration == [NSNull null] ? image : [image imageWithSymbolConfiguration: configuration];
                NSRect box = [one alignmentRect];
                printf("\t%g %g %g %g %g %g", [one size].width, [one size].height, box.origin.x, box.origin.y, box.size.width, box.size.height);
            }
        printf("\n");
        [inner release];
    }
    [pool release];
    return 0;
}

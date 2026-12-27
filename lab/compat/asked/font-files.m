// Asked by the cloud lab, 24 December 2026: which font files macOS has, and which faces are in them in which order. Darling now makes files under these names from
// the host's free fonts, for programs that open font files themselves; it guesses the order of the faces and the names in SFNS.ttf and SFNSMono.ttf.
// Only names are printed, nothing out of the fonts.
// Build: clang -framework Foundation -framework CoreText font-files.m -o font-files (no ARC); run: ./font-files > font-files.macos
// Each line: the path below the folder, the number of the face, PostScript name, family, style. The last lines: the file that CoreText names for some fonts.
#import <CoreText/CoreText.h>
#import <Foundation/Foundation.h>
#include <stdio.h>

static const char *text(CTFontDescriptorRef descriptor, CFStringRef key) {
    id value = [(id) CTFontDescriptorCopyAttribute(descriptor, key) autorelease];
    return value != nil ? [[value description] UTF8String] : "none";
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    printf("# macOS %s\n", [[[NSProcessInfo processInfo] operatingSystemVersionString] UTF8String]);
    for (NSString *folder in @[ @"/System/Library/Fonts", @"/Library/Fonts" ]) {
        NSArray *paths = [[[NSFileManager defaultManager] subpathsAtPath: folder] sortedArrayUsingSelector: @selector(compare:)];
        for (NSString *path in paths) {
            NSURL *url = [NSURL fileURLWithPath: [folder stringByAppendingPathComponent: path]];
            NSArray *faces = [(NSArray *) CTFontManagerCreateFontDescriptorsFromURL((CFURLRef) url) autorelease];
            NSUInteger number = 0;
            for (id face in faces) {
                CTFontDescriptorRef each = (CTFontDescriptorRef) face;
                printf("%s/%s\t%lu\t%s\t%s\t%s\n", [folder UTF8String], [path UTF8String], (unsigned long) number++, text(each, kCTFontNameAttribute),
                       text(each, kCTFontFamilyNameAttribute), text(each, kCTFontStyleNameAttribute));
            }
        }
    }
    for (NSString *name in @[ @"Helvetica", @"HelveticaNeue", @"Menlo-Regular", @"Monaco", @"Geneva", @"Courier", @"Times-Roman", @"LucidaGrande", @"ArialMT",
                              @"TimesNewRomanPSMT", @"CourierNewPSMT", @"Georgia", @"Verdana" ]) {
        CTFontRef font = CTFontCreateWithName((CFStringRef) name, 12, NULL);
        NSURL *url = [(id) CTFontCopyAttribute(font, kCTFontURLAttribute) autorelease];
        printf("url\t%s\t%s\n", [name UTF8String], [[url path] UTF8String]);
        CFRelease(font);
    }
    [pool release];
    return 0;
}

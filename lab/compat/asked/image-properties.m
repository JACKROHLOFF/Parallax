// Asked by the cloud lab, 24 December 2026: what ImageIO says about small picture files whose every byte is known, and which size AppKit gives them.
// Darling now reads the resolution of PNG, JPEG and TIFF files. Open: is 5669 pixels a metre 144 or 143.9926 dots per inch; which keys are there without the
// matching chunk; ProfileName; what macOS writes for a resolution of 72; drawing into a bitmap whose size isn't its number of pixels; lockFocus.
// Build: clang -framework AppKit -framework ImageIO -lz image-properties.m -o image-properties (no ARC); run: ./image-properties > image-properties.macos
#import <AppKit/AppKit.h>
#import <ImageIO/ImageIO.h>
#include <stdio.h>
#include <zlib.h>

static void say(NSString *title, id value) { printf("%s: %s\n", [title UTF8String], [[[[value description] componentsSeparatedByCharactersInSet: [NSCharacterSet newlineCharacterSet]] componentsJoinedByString: @" "] UTF8String]); }
static void tell(NSString *title, NSData *data) {
    CGImageSourceRef source = CGImageSourceCreateWithData((CFDataRef) data, NULL);
    NSDictionary *p = source ? [(id) CGImageSourceCopyPropertiesAtIndex(source, 0, NULL) autorelease] : nil;
    NSData *text = p ? [NSPropertyListSerialization dataWithPropertyList: p format: NSPropertyListXMLFormat_v1_0 options: 0 error: NULL] : nil;
    say([title stringByAppendingString: @", properties"], text ? [[[NSString alloc] initWithData: text encoding: NSUTF8StringEncoding] autorelease] : p);
    if (source) say([title stringByAppendingString: @", of the file"], [(id) CGImageSourceCopyProperties(source, NULL) autorelease]);
    say([title stringByAppendingString: @", size"], NSStringFromSize([[[[NSImage alloc] initWithData: data] autorelease] size]));
}
static void chunk(NSMutableData *png, const char *name, const void *data, uint32_t size) {
    uint32_t big = CFSwapInt32HostToBig(size), sum;
    [png appendBytes: &big length: 4];
    NSUInteger at = [png length];
    [png appendBytes: name length: 4]; [png appendBytes: data length: size];
    sum = CFSwapInt32HostToBig((uint32_t) crc32(0, (const Bytef *) [png bytes] + at, size + 4));
    [png appendBytes: &sum length: 4];
}
// colours: the PNG colour type; perMetre: 0 for no pHYs chunk; more: gamma, intent, texts, Exif
static NSData *png(int colours, uint32_t perMetre, BOOL more) {
    unsigned char ihdr[13] = { 0, 0, 0, 100, 0, 0, 0, 50, 8, colours, 0, 0, 0 }, phys[9] = { perMetre >> 24, perMetre >> 16, perMetre >> 8, perMetre, perMetre >> 24, perMetre >> 16, perMetre >> 8, perMetre, 1 };
    static const unsigned char gama[4] = { 0, 0, 0xb1, 0x8f }, srgb[1] = { 0 }, plte[6] = { 255, 0, 0, 0, 0, 255 }, trns[2] = { 255, 0 },
        exif[26] = { 'M', 'M', 0, 42, 0, 0, 0, 8, 0, 1, 1, 0x12, 0, 3, 0, 0, 0, 1, 0, 6, 0, 0, 0, 0, 0, 0 };
    int channels = colours == 6 ? 4 : colours == 2 ? 3 : colours == 4 ? 2 : 1;
    NSMutableData *rows = [NSMutableData dataWithLength: (100 * channels + 1) * 50], *packed = [NSMutableData dataWithLength: 10000], *d = [NSMutableData dataWithBytes: "\x89PNG\r\n\x1a\n" length: 8];
    uLongf size = 10000;
    compress([packed mutableBytes], &size, [rows bytes], [rows length]);
    chunk(d, "IHDR", ihdr, 13);
    if (more) { chunk(d, "gAMA", gama, 4); chunk(d, "sRGB", srgb, 1); chunk(d, "eXIf", exif, 26); chunk(d, "tEXt", "Title\0Caf\xe9", 10); chunk(d, "tEXt", "Software\0Pixels", 15); }
    if (perMetre) chunk(d, "pHYs", phys, 9);
    if (colours == 3) { chunk(d, "PLTE", plte, 6); if (more) chunk(d, "tRNS", trns, 2); }
    chunk(d, "IDAT", [packed bytes], (uint32_t) size); chunk(d, "IEND", "", 0);
    return d;
}
static NSBitmapImageRep *bitmap(int w, int h, NSSize size) {
    NSBitmapImageRep *b = [[[NSBitmapImageRep alloc] initWithBitmapDataPlanes: NULL pixelsWide: w pixelsHigh: h bitsPerSample: 8 samplesPerPixel: 4 hasAlpha: YES isPlanar: NO colorSpaceName: NSDeviceRGBColorSpace bytesPerRow: 0 bitsPerPixel: 0] autorelease];
    [b setSize: size];
    return b;
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    [NSApplication sharedApplication];
    printf("# macOS %s, screen scale %g\n", [[[NSProcessInfo processInfo] operatingSystemVersionString] UTF8String], [[NSScreen mainScreen] backingScaleFactor]);
    for (int c = 0; c <= 6; c++) if (c != 1 && c != 5) for (int m = 0; m < 2; m++) tell([NSString stringWithFormat: @"PNG colour type %d%@", c, m ? @" with everything" : @""], png(c, m ? 5669 : 0, m));
    for (NSNumber *n in @[ @2835, @2834, @3780, @5669, @5670, @5906, @11811 ]) tell([NSString stringWithFormat: @"PNG %@ a metre", n], png(2, [n unsignedIntValue], NO));
    NSArray *types = @[ @"public.png", @"public.jpeg", @"public.tiff" ];
    int kinds[] = { NSBitmapImageFileTypePNG, NSBitmapImageFileTypeJPEG, NSBitmapImageFileTypeTIFF };
    for (int i = 0; i < 3; i++) {
        for (NSNumber *n in @[ @0, @72, @144, @100.5 ]) {
            NSMutableData *d = [NSMutableData data];
            CGImageDestinationRef out = CGImageDestinationCreateWithData((CFMutableDataRef) d, (CFStringRef) types[i], 1, NULL);
            CGImageDestinationAddImage(out, [bitmap(100, 50, NSMakeSize(100, 50)) CGImage], (CFDictionaryRef) ([n intValue] ? @{ (id) kCGImagePropertyDPIWidth: n, (id) kCGImagePropertyDPIHeight: n } : @{}));
            CGImageDestinationFinalize(out);
            tell([NSString stringWithFormat: @"%@ written with %@ dpi", types[i], n], d);
            say(@"its first bytes", [d subdataWithRange: NSMakeRange(0, MIN([d length], 240))]);
        }
        tell([NSString stringWithFormat: @"%@ of a bitmap of 100 pixels, 50 points", types[i]], [bitmap(100, 50, NSMakeSize(50, 25)) representationUsingType: kinds[i] properties: @{}]);
    }
    NSBitmapImageRep *b = bitmap(100, 50, NSMakeSize(50, 25));
    NSGraphicsContext *context = [NSGraphicsContext graphicsContextWithBitmapImageRep: b];
    CGAffineTransform t = CGContextGetCTM([context CGContext]), u = CGContextGetUserSpaceToDeviceSpaceTransform([context CGContext]);
    printf("context of a bitmap of 100 pixels, 50 points: CTM %g %g %g %g %g %g, to the device %g %g\n", t.a, t.b, t.c, t.d, t.tx, t.ty, u.a, u.d);
    for (int f = 0; f < 2; f++) {
        NSImage *image = [[[NSImage alloc] initWithSize: NSMakeSize(20.5, 10)] autorelease];
        [image lockFocusFlipped: f];
        t = CGContextGetCTM([[NSGraphicsContext currentContext] CGContext]);
        [image unlockFocus];
        say([NSString stringWithFormat: @"lockFocus of 20.5 x 10, flipped %d, CTM %g %g %g %g %g %g", f, t.a, t.b, t.c, t.d, t.tx, t.ty], image);
    }
    NSView *view = [[[NSView alloc] initWithFrame: NSMakeRect(0, 0, 40, 20)] autorelease];
    say(@"bitmap for a view without a window", [view bitmapImageRepForCachingDisplayInRect: [view bounds]]);
    [pool release];
    return 0;
}

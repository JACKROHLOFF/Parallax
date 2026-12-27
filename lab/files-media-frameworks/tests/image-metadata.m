// image-metadata.m: what is written into a picture is there when it is read again, and a converted picture keeps what its source held.
//   clang -o t image-metadata.m -framework Foundation -framework CoreFoundation -framework CoreGraphics -framework ImageIO && ./t
#include "check.h"
#import <CoreGraphics/CoreGraphics.h>
#import <ImageIO/ImageIO.h>

static CGImageRef picture(size_t w, size_t h) {
  CGColorSpaceRef rgb = CGColorSpaceCreateDeviceRGB();
  CGContextRef c = CGBitmapContextCreate(NULL, w, h, 8, w * 4, rgb, kCGImageAlphaPremultipliedLast);
  CGContextSetRGBFillColor(c, 1, 0, 0, 1); CGContextFillRect(c, CGRectMake(0, 0, w, h / 2));
  CGContextSetRGBFillColor(c, 0, 0, 1, 1); CGContextFillRect(c, CGRectMake(0, h / 2, w, h - h / 2));
  CGImageRef i = CGBitmapContextCreateImage(c); CGContextRelease(c); CGColorSpaceRelease(rgb); return i;
}
static NSDictionary *properties(NSData *d) {
  CGImageSourceRef s = CGImageSourceCreateWithData((CFDataRef)d, NULL); if (!s) return nil;
  NSDictionary *p = [(NSDictionary *)CGImageSourceCopyPropertiesAtIndex(s, 0, NULL) autorelease]; CFRelease(s); return p;
}
static void look(const char *what, NSDictionary *p) {
  NSString *date = [[p objectForKey: @"{Exif}"] objectForKey: @"DateTimeOriginal"];
  id latitude = [[p objectForKey: @"{GPS}"] objectForKey: @"Latitude"];
  int turned = [[p objectForKey: @"Orientation"] intValue];
  char name[80];
  snprintf(name, sizeof name, "%s orientation", what); expect(turned == 6, name, "got %d, expected 6", turned);
  snprintf(name, sizeof name, "%s date taken", what); expect([date isEqual: @"2020:02:03 04:05:06"], name, "got %s, expected 2020:02:03 04:05:06", date ? [date UTF8String] : "none");
  snprintf(name, sizeof name, "%s place", what); expect(latitude && fabs([latitude doubleValue] - 12.5) < 0.001, name, "got %s, expected 12.5", latitude ? [[latitude description] UTF8String] : "none");
}
static void put(NSMutableData *d, unsigned v, int bytes) { while (bytes--) { unsigned char c = v >> (8 * bytes); [d appendBytes: &c length: 1]; } }
static void entry(NSMutableData *d, unsigned tag, unsigned type, unsigned count, unsigned value) { put(d, tag, 2); put(d, type, 2); put(d, count, 4); put(d, value, 4); }
static NSData *exif(void) { // one Exif segment: orientation 6, a date, 12 degrees 30 minutes north
  NSMutableData *t = [NSMutableData dataWithBytes: "MM\0*\0\0\0\10" length: 8];
  put(t, 3, 2); entry(t, 0x112, 3, 1, 6u << 16); entry(t, 0x8769, 4, 1, 50); entry(t, 0x8825, 4, 1, 88); put(t, 0, 4); // 8 to 50
  put(t, 1, 2); entry(t, 0x9003, 2, 20, 68); put(t, 0, 4); [t appendBytes: "2020:02:03 04:05:06" length: 20]; // 50, the text from 68 to 88
  put(t, 2, 2); entry(t, 1, 2, 2, 'N' << 24); entry(t, 2, 5, 3, 118); put(t, 0, 4); // 88 to 118
  put(t, 12, 4); put(t, 1, 4); put(t, 30, 4); put(t, 1, 4); put(t, 0, 4); put(t, 1, 4);
  NSMutableData *d = [NSMutableData dataWithBytes: "\xff\xe1" length: 2]; put(d, (unsigned)[t length] + 8, 2); [d appendBytes: "Exif\0\0" length: 6]; [d appendData: t]; return d;
}
int main(void) {
  @autoreleasepool {
    CGImageRef image = picture(40, 20);
    NSDictionary *held = @{@"Orientation": @6, @"{Exif}": @{@"DateTimeOriginal": @"2020:02:03 04:05:06"}, @"{GPS}": @{@"Latitude": @12.5, @"LatitudeRef": @"N"}};
    NSMutableData *first = [NSMutableData data];
    CGImageDestinationRef d = CGImageDestinationCreateWithData((CFMutableDataRef)first, CFSTR("public.jpeg"), 1, NULL);
    CGImageDestinationAddImage(d, image, (CFDictionaryRef)held);
    expect(CGImageDestinationFinalize(d), "a JPEG is written", "Finalize answered false"); CFRelease(d);
    look("written", properties(first));
    // The source of the second step gets its Exif by hand, so that it is judged alone.
    NSMutableData *plain = [NSMutableData data], *second = [NSMutableData data];
    d = CGImageDestinationCreateWithData((CFMutableDataRef)plain, CFSTR("public.jpeg"), 1, NULL); CGImageDestinationAddImage(d, image, NULL); CGImageDestinationFinalize(d); CFRelease(d);
    NSMutableData *source = [NSMutableData dataWithBytes: [plain bytes] length: 2]; [source appendData: exif()]; [source appendBytes: (const char *)[plain bytes] + 2 length: [plain length] - 2];
    look("source", properties(source));
    CGImageSourceRef s = CGImageSourceCreateWithData((CFDataRef)source, NULL);
    d = CGImageDestinationCreateWithData((CFMutableDataRef)second, CFSTR("public.jpeg"), 1, NULL);
    CGImageDestinationAddImageFromSource(d, s, 0, (CFDictionaryRef)@{@"kCGImageDestinationLossyCompressionQuality": @0.5});
    expect(CGImageDestinationFinalize(d), "a JPEG is made smaller", "Finalize answered false"); CFRelease(d); CFRelease(s);
    look("made smaller", properties(second));
    CGImageRelease(image);
  }
  return finish();
}

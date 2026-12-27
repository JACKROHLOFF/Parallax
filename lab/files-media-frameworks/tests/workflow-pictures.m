// workflow-pictures.m: what a picture converter does: write each common format, read it back, compare the colours, make a small preview, turn a photo upright.
//   clang -o t workflow-pictures.m -framework Foundation -framework CoreFoundation -framework CoreGraphics -framework ImageIO && ./t
#include "check.h"
#import <CoreGraphics/CoreGraphics.h>
#import <ImageIO/ImageIO.h>
static CGContextRef canvas(size_t w, size_t h, unsigned char *bytes) { CGColorSpaceRef rgb = CGColorSpaceCreateWithName(kCGColorSpaceSRGB); CGContextRef c = CGBitmapContextCreate(bytes, w, h, 8, w * 4, rgb, kCGImageAlphaPremultipliedLast); CGColorSpaceRelease(rgb); return c; }
static void at(CGImageRef i, size_t x, size_t y, int out[4]) { // the pixel x from the left, y from the top
  size_t w = CGImageGetWidth(i), h = CGImageGetHeight(i); unsigned char *b = calloc(w * h, 4); CGContextRef c = canvas(w, h, b);
  CGContextDrawImage(c, CGRectMake(0, 0, w, h), i); for (int k = 0; k < 4; k++) out[k] = b[(y * w + x) * 4 + k]; CGContextRelease(c); free(b);
}
static BOOL near(int a[4], int r, int g, int b, int off) { return abs(a[0] - r) <= off && abs(a[1] - g) <= off && abs(a[2] - b) <= off; }
int main(void) {
  @autoreleasepool {
    unsigned char *none = NULL; CGContextRef c = canvas(120, 80, none); // red above left, green above right, blue below
    CGContextSetRGBFillColor(c, 0, 0, 1, 1); CGContextFillRect(c, CGRectMake(0, 0, 120, 40)); CGContextSetRGBFillColor(c, 1, 0, 0, 1); CGContextFillRect(c, CGRectMake(0, 40, 60, 40)); CGContextSetRGBFillColor(c, 0, 1, 0, 1); CGContextFillRect(c, CGRectMake(60, 40, 60, 40));
    CGImageRef image = CGBitmapContextCreateImage(c); CGContextRelease(c); NSMutableData *jpeg = nil;
    struct { const char *type; int off; } kinds[] = {{"public.png", 1}, {"public.jpeg", 12}, {"public.tiff", 1}, {"com.compuserve.gif", 1}, {"com.microsoft.bmp", 1}, {"public.heic", 16}, {"public.jpeg-2000", 12}, {"com.apple.icns", 1}, {"org.webmproject.webp", 12}};
    for (size_t k = 0; k < sizeof kinds / sizeof *kinds; k++) {
      NSString *type = [NSString stringWithUTF8String: kinds[k].type]; char name[120]; NSMutableData *data = [NSMutableData data];
      CGImageDestinationRef d = CGImageDestinationCreateWithData((CFMutableDataRef)data, (CFStringRef)type, 1, NULL);
      if (k >= 7) { printf("note %s %s be written\n", kinds[k].type, d ? "can" : "can't"); if (d) CFRelease(d); continue; } // icns needs its own sizes; WebP is only read on macOS
      snprintf(name, sizeof name, "%s is written", kinds[k].type); BOOL good = NO; if (d) { CGImageDestinationAddImage(d, image, NULL); good = CGImageDestinationFinalize(d); CFRelease(d); } expect(good, name, d ? "Finalize answered false" : "no destination"); if (!good) continue;
      if (k == 1) jpeg = data;
      CGImageSourceRef s = CGImageSourceCreateWithData((CFDataRef)data, NULL); CGImageRef back = s ? CGImageSourceCreateImageAtIndex(s, 0, NULL) : NULL;
      snprintf(name, sizeof name, "%s is known again", kinds[k].type); NSString *found = s ? (NSString *)CGImageSourceGetType(s) : nil; expect([found isEqual: type], name, "got %s", found ? [found UTF8String] : "nothing");
      snprintf(name, sizeof name, "%s keeps the colours", kinds[k].type); int a[4] = {0}, b[4] = {0}, e[4] = {0}; if (back) { at(back, 20, 15, a); at(back, 100, 15, b); at(back, 60, 60, e); }
      expect(back && near(a, 255, 0, 0, kinds[k].off) && near(b, 0, 255, 0, kinds[k].off) && near(e, 0, 0, 255, kinds[k].off), name, "%d,%d,%d %d,%d,%d %d,%d,%d", a[0], a[1], a[2], b[0], b[1], b[2], e[0], e[1], e[2]);
      if (back) CGImageRelease(back); if (s) CFRelease(s);
    }
    if (jpeg) { // a photo taken upright: direction 6, so the file's left column is the top row
      NSMutableData *turned = [NSMutableData data]; CGImageDestinationRef d = CGImageDestinationCreateWithData((CFMutableDataRef)turned, CFSTR("public.jpeg"), 1, NULL); CGImageDestinationAddImage(d, image, (CFDictionaryRef)@{@"Orientation": @6}); CGImageDestinationFinalize(d); CFRelease(d);
      CGImageSourceRef s = CGImageSourceCreateWithData((CFDataRef)turned, NULL);
      CGImageRef small = CGImageSourceCreateThumbnailAtIndex(s, 0, (CFDictionaryRef)@{(id)kCGImageSourceCreateThumbnailFromImageAlways: @YES, (id)kCGImageSourceCreateThumbnailWithTransform: @YES, (id)kCGImageSourceThumbnailMaxPixelSize: @60});
      size_t w = small ? CGImageGetWidth(small) : 0, h = small ? CGImageGetHeight(small) : 0; expect(w == 40 && h == 60, "a small upright preview", "got %zux%zu, expected 40x60", w, h);
      int a[4] = {0}, b[4] = {0}, e[4] = {0}; if (w == 40 && h == 60) { at(small, 30, 10, a); at(small, 30, 50, b); at(small, 8, 30, e); } // red above right, green below right, blue left
      expect(near(a, 255, 0, 0, 25) && near(b, 0, 255, 0, 25) && near(e, 0, 0, 255, 25), "turned the right way", "%d,%d,%d %d,%d,%d %d,%d,%d", a[0], a[1], a[2], b[0], b[1], b[2], e[0], e[1], e[2]);
      if (small) CGImageRelease(small); CFRelease(s);
    }
    CGImageRelease(image);
  }
  return finish();
}

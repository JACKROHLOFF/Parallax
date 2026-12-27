// image-animated-gif.m: a GIF of three pictures has three pictures, each with its time, and repeats for ever.
//   clang -o t image-animated-gif.m -framework Foundation -framework CoreFoundation -framework CoreGraphics -framework ImageIO && ./t
#include "check.h"
#import <CoreGraphics/CoreGraphics.h>
#import <ImageIO/ImageIO.h>

int main(void) {
  @autoreleasepool {
    NSMutableData *data = [NSMutableData data];
    CGImageDestinationRef d = CGImageDestinationCreateWithData((CFMutableDataRef)data, CFSTR("com.compuserve.gif"), 3, NULL);
    CGImageDestinationSetProperties(d, (CFDictionaryRef)@{@"{GIF}": @{@"LoopCount": @0}});
    CGColorSpaceRef rgb = CGColorSpaceCreateDeviceRGB();
    for (int i = 0; i < 3; i++) {
      CGContextRef c = CGBitmapContextCreate(NULL, 16, 16, 8, 64, rgb, kCGImageAlphaPremultipliedLast);
      CGContextSetRGBFillColor(c, i == 0, i == 1, i == 2, 1); CGContextFillRect(c, CGRectMake(0, 0, 16, 16));
      CGImageRef image = CGBitmapContextCreateImage(c); CGContextRelease(c);
      CGImageDestinationAddImage(d, image, (CFDictionaryRef)@{@"{GIF}": @{@"DelayTime": @0.5}}); CGImageRelease(image);
    }
    expect(CGImageDestinationFinalize(d), "the GIF is written", "Finalize answered false"); CFRelease(d);

    // The bytes, so that a reader's own faults don't count: one header, one end, three pictures, their times, the word that repeats it.
    const unsigned char *b = [data bytes]; size_t n = [data length], at = 13, pictures = 0, timed = 0; BOOL repeats = NO, ended = NO;
    if (n > 13 && (b[10] & 0x80)) at += 3u << ((b[10] & 7) + 1);
    while (at < n && !ended) {
      if (b[at] == 0x3B) { ended = YES; at++; }
      else if (b[at] == 0x21 && at + 2 < n) {
        if (b[at + 1] == 0xF9 && at + 5 < n && (b[at + 4] | b[at + 5] << 8) == 50) timed++;
        if (b[at + 1] == 0xFF && at + 14 < n && !memcmp(b + at + 3, "NETSCAPE2.0", 11)) repeats = YES;
        at += 2; while (at < n && b[at]) at += b[at] + 1; at++;
      } else if (b[at] == 0x2C && at + 9 < n) {
        pictures++; size_t table = b[at + 9] & 0x80 ? 3u << ((b[at + 9] & 7) + 1) : 0;
        at += 10 + table + 1; while (at < n && b[at]) at += b[at] + 1; at++;
      } else break;
    }
    expect(ended && at == n, "one file, ended once", "%zu bytes after the first end", n - at);
    expect(pictures == 3, "three pictures", "got %zu, expected 3", pictures);
    expect(timed == 3, "half a second each", "got %zu pictures with that time, expected 3", timed);
    expect(repeats, "repeats for ever", "no such mark in the file");
    CGImageSourceRef s = CGImageSourceCreateWithData((CFDataRef)data, NULL);
    size_t seen = s ? CGImageSourceGetCount(s) : 0; expect(seen == 3, "three pictures read", "got %zu, expected 3", seen);
    if (s) CFRelease(s); CGColorSpaceRelease(rgb);
  }
  return finish();
}

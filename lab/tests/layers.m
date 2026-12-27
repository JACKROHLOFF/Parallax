// One thread swaps a layer's picture, colour and sublayers without pause while the main thread reads them as the renderer does
#import <Foundation/NSObject.h>
#import <Foundation/NSArray.h>
#import <Foundation/NSAutoreleasePool.h>
#import <CoreGraphics/CoreGraphics.h>
@interface CALayer : NSObject
+ (instancetype) layer; @property(retain) id contents; @property CGColorRef backgroundColor; @property(copy) NSArray *sublayers; @property(getter=isHidden) BOOL hidden;
@end
#include <stdlib.h>
#include <time.h>
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>
static CALayer *layer; static volatile int stop;
static CGImageRef image(void) { CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB(); CGContextRef c = CGBitmapContextCreate(0, 8, 8, 8, 32, cs, kCGImageAlphaPremultipliedFirst); CGImageRef i = CGBitmapContextCreateImage(c); CGContextRelease(c); CGColorSpaceRelease(cs); return i; }
static void *swap(void *x) { while (!stop) @autoreleasepool { CGImageRef i = image(); [layer setContents: (id) i]; CGImageRelease(i); CGFloat v[4] = { 1, 0, 0, 1 }; CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB(); CGColorRef k = CGColorCreate(cs, v); v[1] = rand() % 100 / 100.0; CGColorRef l = CGColorCreate(cs, v); [layer setBackgroundColor: k]; [layer setBackgroundColor: l]; CGColorRelease(k); CGColorRelease(l); CGColorSpaceRelease(cs); [layer setSublayers: @[ [CALayer layer], [CALayer layer] ]]; } return 0; }
int main(void) { layer = [CALayer new]; pthread_t t; pthread_create(&t, 0, swap, 0); long n = 0, w = 0; time_t end = time(0) + 6;
  while (time(0) < end) @autoreleasepool { for (int i = 0; i < 200; i++) { id c = [layer contents]; if (c) w += CGImageGetWidth((CGImageRef) c); CGColorRef k = [layer backgroundColor]; if (k) w += CGColorGetNumberOfComponents(k); for (CALayer *s in [layer sublayers]) w += [s isHidden]; n++; } }
  stop = 1; pthread_join(t, 0); printf("read %ld times without a crash\n", n); return 0; }

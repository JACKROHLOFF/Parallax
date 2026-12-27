// media-thumbnail.m: QuickLook makes a small picture of a picture file and of a text file (Apple's page on QLThumbnailGenerator). A failure for the text counts as a note only.
// clang -framework QuickLookThumbnailing -framework AppKit -framework ImageIO -framework CoreGraphics media-thumbnail.m
#import <QuickLookThumbnailing/QuickLookThumbnailing.h>
#import <ImageIO/ImageIO.h>
#import <AppKit/AppKit.h>
#include "check.h"
static CGImageRef thumbnail(NSURL *file, NSError **error) {
  __block CGImageRef image = NULL; __block NSError *why = nil; __block BOOL over = NO;
  QLThumbnailGenerationRequest *r = [[QLThumbnailGenerationRequest alloc] initWithFileAtURL: file size: CGSizeMake(64, 64) scale: 1 representationTypes: QLThumbnailGenerationRequestRepresentationTypeThumbnail];
  [[QLThumbnailGenerator sharedGenerator] generateBestRepresentationForRequest: r completionHandler: ^(QLThumbnailRepresentation *t, NSError *e) { image = t ? CGImageRetain([t CGImage]) : NULL; why = [e retain]; over = YES; }];
  waitFor(10, ^{ return over; }); if (!over) why = [NSError errorWithDomain: @"no answer in 10 s" code: 0 userInfo: nil]; *error = why; return image;
}
int main(void) { @autoreleasepool {
  CGColorSpaceRef rgb = CGColorSpaceCreateWithName(kCGColorSpaceSRGB); CGContextRef c = CGBitmapContextCreate(NULL, 400, 200, 8, 0, rgb, kCGImageAlphaPremultipliedLast);
  CGContextSetRGBFillColor(c, 0, 0, 1, 1); CGContextFillRect(c, CGRectMake(0, 0, 400, 200)); CGImageRef blue = CGBitmapContextCreateImage(c);
  NSURL *file = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"blue.png"]];
  CGImageDestinationRef d = CGImageDestinationCreateWithURL((CFURLRef) file, CFSTR("public.png"), 1, NULL); CGImageDestinationAddImage(d, blue, NULL); expect(CGImageDestinationFinalize(d), "the picture is written", "false");
  NSError *error = nil; CGImageRef t = thumbnail(file, &error);
  expect(t != NULL, "a picture has a thumbnail", "none, %s", [[error description] UTF8String]);
  if (t) expect(CGImageGetWidth(t) == 64 && CGImageGetHeight(t) == 32, "in its proportions", "%zu x %zu, expected 64 x 32", CGImageGetWidth(t), CGImageGetHeight(t));
  NSURL *text = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"words.txt"]]; [@"some words\nand more\n" writeToURL: text atomically: YES encoding: NSUTF8StringEncoding error: NULL];
  t = thumbnail(text, &error); printf("note a text's thumbnail: %s\n", t ? "made" : [[error description] UTF8String]);
  return finish();
} }

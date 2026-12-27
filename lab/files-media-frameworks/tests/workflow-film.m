// workflow-film.m: what a screen recorder does: write 30 pictures as an H.264 film, open it, know its size and length, read the pictures again and take a still of it.
//   clang -o t workflow-film.m -framework Foundation -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework CoreGraphics && ./t
#include "check.h"
#import <AVFoundation/AVFoundation.h>
#import <CoreGraphics/CoreGraphics.h>
#import <CoreMedia/CoreMedia.h>
#import <CoreVideo/CoreVideo.h>
@interface NSObject (Film) // names that Darling's headers lack
- (id) initWithAssetWriterInput: (id) input sourcePixelBufferAttributes: (NSDictionary *) attributes;
- (BOOL) appendPixelBuffer: (CVPixelBufferRef) buffer withPresentationTime: (CMTime) time;
- (void) finishWritingWithCompletionHandler: (void (^)(void)) handler;
- (id) initWithAsset: (id) asset;
- (CGImageRef) copyCGImageAtTime: (CMTime) time actualTime: (CMTime *) actual error: (NSError **) error;
@end
static CVPixelBufferRef frame(int i) { // the left i thirtieths white, the rest red
  CVPixelBufferRef b = NULL; CVPixelBufferCreate(NULL, 320, 240, kCVPixelFormatType_32BGRA, NULL, &b); if (!b) return NULL; CVPixelBufferLockBaseAddress(b, 0); char *base = CVPixelBufferGetBaseAddress(b); size_t row = CVPixelBufferGetBytesPerRow(b);
  for (int y = 0; y < 240; y++) for (int x = 0; x < 320; x++) ((unsigned *)(base + y * row))[x] = x < i * 320 / 30 ? 0xFFFFFFFF : 0xFFFF0000; CVPixelBufferUnlockBaseAddress(b, 0); return b;
}
int main(void) {
  @autoreleasepool {
    NSURL *url = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"film.mp4"]]; NSError *error = nil;
    AVAssetWriter *w = [[AVAssetWriter alloc] initWithURL: url fileType: @"public.mpeg-4" error: &error]; expect(w != nil, "a film is begun", "%s", [[error description] UTF8String]); if (!w) return finish();
    AVAssetWriterInput *in = [AVAssetWriterInput assetWriterInputWithMediaType: AVMediaTypeVideo outputSettings: @{@"AVVideoCodecKey": @"avc1", @"AVVideoWidthKey": @320, @"AVVideoHeightKey": @240}];
    id adaptor = [[NSClassFromString(@"AVAssetWriterInputPixelBufferAdaptor") alloc] initWithAssetWriterInput: in sourcePixelBufferAttributes: nil]; expect([w canAddInput: in], "it takes pictures", "canAddInput is NO"); [w addInput: in];
    expect([w startWriting], "writing begins", "%s", [[[w error] description] UTF8String]); [w startSessionAtSourceTime: CMTimeMake(0, 30)]; int put = 0;
    for (int i = 0; i < 30; i++) { if (!waitFor(5, ^BOOL { return [in isReadyForMoreMediaData]; })) break; CVPixelBufferRef b = frame(i); if ([adaptor appendPixelBuffer: b withPresentationTime: CMTimeMake(i, 30)]) put++; if (b) CVPixelBufferRelease(b); } expect(put == 30, "30 pictures go in", "got %d: %s", put, [[[w error] description] UTF8String] ?: "no error");
    [in markAsFinished]; __block BOOL over = NO; [(id)w finishWritingWithCompletionHandler: ^{ over = YES; }]; expect(waitFor(20, ^BOOL { return over; }), "the end is told", "nothing in 20 s"); expect([w status] == AVAssetWriterStatusCompleted, "the film is whole", "status %ld: %s", (long)[w status], [[[w error] description] UTF8String] ?: "no error");

    AVURLAsset *film = [AVURLAsset URLAssetWithURL: url options: nil]; NSArray *tracks = [film tracksWithMediaType: AVMediaTypeVideo]; expect([tracks count] == 1, "it has one track of pictures", "got %lu", (unsigned long)[tracks count]); if (![tracks count]) return finish();
    double length = CMTimeGetSeconds([film duration]); expect(fabs(length - 1) < 0.05, "it lasts a second", "got %.3f", length); CGSize size = [[tracks objectAtIndex: 0] naturalSize]; expect(size.width == 320 && size.height == 240, "in its size", "got %gx%g", size.width, size.height);
    AVAssetReader *r = [AVAssetReader assetReaderWithAsset: film error: &error]; AVAssetReaderTrackOutput *o = [AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack: [tracks objectAtIndex: 0] outputSettings: @{(id)kCVPixelBufferPixelFormatTypeKey: @(kCVPixelFormatType_32BGRA)}];
    [r addOutput: o]; expect([r startReading], "it can be read", "%s", [[[r error] description] UTF8String]); int got = 0, right = 0; CMSampleBufferRef s; double before = -1; BOOL inOrder = YES;
    while ((s = [o copyNextSampleBuffer])) { CVPixelBufferRef b = CMSampleBufferGetImageBuffer(s); double t = CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(s)); if (b) { if (t <= before) inOrder = NO; before = t; CVPixelBufferLockBaseAddress(b, 1); unsigned char *p = (unsigned char *)CVPixelBufferGetBaseAddress(b) + 120 * CVPixelBufferGetBytesPerRow(b) + 160 * 4; if ((p[1] > 128) == (got > 15)) right++; CVPixelBufferUnlockBaseAddress(b, 1); got++; } CFRelease(s); }
    expect(got == 30, "all 30 come back", "got %d", got); expect(inOrder, "in order", "a time went back"); expect(right >= 29, "with what was in them", "%d right", right);
    id g = [[NSClassFromString(@"AVAssetImageGenerator") alloc] initWithAsset: film]; CGImageRef still = [g copyCGImageAtTime: CMTimeMake(20, 30) actualTime: NULL error: &error]; expect(still && CGImageGetWidth(still) == 320, "a still of it", "%s", [[error description] UTF8String] ?: "none"); if (still) CGImageRelease(still);
    [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
  }
  return finish();
}

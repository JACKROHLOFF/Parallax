// media-photo-capture.m: a photo is taken, or its delegate is told why not. Needs a camera and the right to use it; without one it says so and ends with 77, which is no pass.
//   clang -o t media-photo-capture.m -framework Foundation -framework AVFoundation -framework CoreMedia && ./t
#include "check.h"
#import <AVFoundation/AVFoundation.h>
@interface NSObject (Photo) // Darling's headers lack them
- (void) capturePhotoWithSettings: (id) settings delegate: (id) delegate;
+ (id) photoSettings;
@end
@interface Taken : NSObject { @public int ended; BOOL failed; } @end
@implementation Taken
- (void) captureOutput: (id) output didFinishProcessingPhoto: (id) photo error: (NSError *) error { printf("note processed, error %s\n", error ? [[error description] UTF8String] : "none"); }
- (void) captureOutput: (id) output didFinishCaptureForResolvedSettings: (id) settings error: (NSError *) error { ended++; failed = error != nil; }
@end
int main(void) {
  @autoreleasepool {
    AVCaptureDevice *camera = [AVCaptureDevice defaultDeviceWithMediaType: AVMediaTypeVideo]; if (!camera) { printf("skipped: no camera\n"); return 77; }
    NSError *error = nil; AVCaptureDeviceInput *in = [AVCaptureDeviceInput deviceInputWithDevice: camera error: &error];
    if (!in) { printf("skipped: the camera can't be opened: %s\n", [[error description] UTF8String]); return 77; }
    AVCaptureSession *session = [AVCaptureSession new]; Class photo = NSClassFromString(@"AVCapturePhotoOutput"); id out = [photo new];
    expect(out != nil, "there is a photo output", "none"); if (!out || ![session canAddInput: in]) return finish();
    [session addInput: in]; expect([session canAddOutput: out], "the session takes it", "canAddOutput is NO"); [session addOutput: out];
    [session startRunning]; waitFor(2, ^BOOL { return NO; });
    Taken *taken = [Taken new];
    @try {
      [out capturePhotoWithSettings: [NSClassFromString(@"AVCapturePhotoSettings") photoSettings] delegate: taken];
      expect(1, "asking for a photo doesn't raise", "");
    } @catch (NSException *x) { expect(0, "asking for a photo doesn't raise", "%s", [[x reason] UTF8String]); }
    waitFor(10, ^BOOL { return taken->ended > 0; });
    expect(taken->ended == 1, "the delegate hears of the end once", "got %d", taken->ended);
    [session stopRunning];
  }
  return finish();
}

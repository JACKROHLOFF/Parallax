// media-export.m: a sound file is exported as M4A with AVAssetExportSession, and AVAudioRecorder makes its file when it is prepared (Apple's pages on both).
// The recorder part only prepares; it never records, so no microphone is opened. clang -framework AVFoundation -framework CoreMedia media-export.m
#import <AVFoundation/AVFoundation.h>
#include <math.h>
#include "check.h"
@interface AVAssetExportSession (TheHeaderOfDarlingLacksThem)
- (instancetype) initWithAsset: (AVAsset *) asset presetName: (NSString *) name;
- (void) setOutputURL: (NSURL *) url;
- (void) setOutputFileType: (NSString *) type;
- (void) exportAsynchronouslyWithCompletionHandler: (void (^)(void)) handler;
- (NSInteger) status;
- (NSError *) error;
@end
@interface AVAudioRecorder (TheHeaderOfDarlingLacksThem)
- (instancetype) initWithURL: (NSURL *) url settings: (NSDictionary *) settings error: (NSError **) error;
- (NSURL *) url;
- (NSDictionary *) settings;
- (BOOL) prepareToRecord;
@end
int main(void) { @autoreleasepool {
  NSURL *wav = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"tone.wav"]], *m4a = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"tone.m4a"]]; NSError *error = nil;
  @autoreleasepool {
    AVAudioFormat *format = [[AVAudioFormat alloc] initStandardFormatWithSampleRate: 44100 channels: 1]; AVAudioPCMBuffer *tone = [[AVAudioPCMBuffer alloc] initWithPCMFormat: format frameCapacity: 44100];
    tone.frameLength = 44100; for (int i = 0; i < 44100; i++) tone.floatChannelData[0][i] = 0.3f * sinf(i * 2 * M_PI * 440 / 44100);
    NSDictionary *settings = [NSDictionary dictionaryWithObjectsAndKeys: [NSNumber numberWithUnsignedInt: kAudioFormatLinearPCM], AVFormatIDKey, [NSNumber numberWithInt: 44100], AVSampleRateKey, [NSNumber numberWithInt: 1], AVNumberOfChannelsKey, [NSNumber numberWithInt: 16], AVLinearPCMBitDepthKey, nil];
    AVAudioFile *out = [[AVAudioFile alloc] initForWriting: wav settings: settings error: &error]; expect(out && [out writeFromBuffer: tone error: &error], "a sound file is written", "%s", [[error description] UTF8String]); [out release];
  }
  AVAssetExportSession *session = [[AVAssetExportSession alloc] initWithAsset: [AVURLAsset URLAssetWithURL: wav options: nil] presetName: @"AVAssetExportPresetAppleM4A"];
  expect(session != nil, "an export session is made", "nil");
  if (session) {
    [session setOutputURL: m4a]; [session setOutputFileType: @"com.apple.m4a-audio"]; __block BOOL over = NO; [session exportAsynchronouslyWithCompletionHandler: ^{ over = YES; }];
    expect(waitFor(12, ^{ return over; }), "its handler is called", "not in 12 s"); expect([session status] == 3 /* completed */, "it is completed", "status %ld, %s", (long) [session status], [[[session error] description] UTF8String]);
    AVAudioFile *back = [[AVAudioFile alloc] initForReading: m4a error: &error]; double seconds = back ? back.length / back.processingFormat.sampleRate : 0; expect(fabs(seconds - 1) < 0.1, "a second of sound came out", "%.3f s, expected 1", seconds);
  }
  NSURL *take = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"take.caf"]]; NSDictionary *pcm = [NSDictionary dictionaryWithObjectsAndKeys: [NSNumber numberWithUnsignedInt: kAudioFormatLinearPCM], AVFormatIDKey, [NSNumber numberWithInt: 44100], AVSampleRateKey, [NSNumber numberWithInt: 1], AVNumberOfChannelsKey, nil];
  AVAudioRecorder *recorder = [[AVAudioRecorder alloc] initWithURL: take settings: pcm error: &error];
  expect([[recorder url] isEqual: take], "a recorder knows its file", "%s", [[[recorder url] description] UTF8String]);
  expect([[recorder settings] count] > 0, "and its settings", "none");
  BOOL ready = [recorder prepareToRecord]; printf("note prepareToRecord says %d, file there %d (no input device: 0 0 is right)\n", ready, [[NSFileManager defaultManager] fileExistsAtPath: [take path]]);
  return finish();
} }

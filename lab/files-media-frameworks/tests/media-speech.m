// media-speech.m: there is a voice, and speaking into a file writes sound. Apple's pages on NSSpeechSynthesizer (availableVoices, startSpeakingString:toURL:, speechSynthesizer:didFinishSpeaking:) and
// AVSpeechSynthesisVoice (speechVoices). Makes no noise: only the file is written.
// clang -framework AppKit -framework AVFoundation -framework AudioToolbox media-speech.m
#import <AppKit/AppKit.h>
#import <AVFoundation/AVFoundation.h>
#import <AudioToolbox/AudioToolbox.h>
#include "check.h"
@interface Listener : NSObject <NSSpeechSynthesizerDelegate> { @public BOOL over, good; } @end
@implementation Listener
- (void) speechSynthesizer: (NSSpeechSynthesizer *) s didFinishSpeaking: (BOOL) finished { over = YES; good = finished; }
@end
int main(void) { @autoreleasepool {
  expect([[NSSpeechSynthesizer availableVoices] count] > 0, "NSSpeechSynthesizer has voices", "0, expected at least 1");
  expect([NSSpeechSynthesizer defaultVoice] != nil, "and a default one", "nil");
  expect([[AVSpeechSynthesisVoice speechVoices] count] > 0, "AVSpeechSynthesisVoice has voices", "0, expected at least 1");
  NSURL *file = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"said.aiff"]];
  NSSpeechSynthesizer *speaker = [[NSSpeechSynthesizer alloc] initWithVoice: nil]; Listener *listener = [Listener new]; speaker.delegate = listener;
  BOOL began = [speaker startSpeakingString: @"one two three" toURL: file]; expect(began, "speaking into a file begins", "NO, expected YES");
  if (began) {
    expect(waitFor(12, ^{ return listener->over; }) && listener->good, "the end is told", "over %d, finished %d, expected 1 1", listener->over, listener->good);
    AudioFileID sound = NULL; Float64 seconds = 0; UInt32 n = sizeof seconds;
    OSStatus e = AudioFileOpenURL((CFURLRef) file, kAudioFileReadPermission, 0, &sound); if (!e) e = AudioFileGetProperty(sound, kAudioFilePropertyEstimatedDuration, &n, &seconds);
    expect(!e && seconds > 0.3 && seconds < 8, "the file holds speech", "status %d, %.2f s, expected 0.3 to 8 s", (int) e, seconds);
  }
  return finish();
} }

// media-system-sound.m: AudioServices.h: a sound file becomes a system sound with a number of its own, and the completion comes when it has been played, not before. It is silent: the file holds a second of nothing.
// clang -framework AudioToolbox -framework Foundation media-system-sound.m
#import <AudioToolbox/AudioToolbox.h>
#include "check.h"
int main(void) { @autoreleasepool {
  NSURL *file = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"nothing.wav"]]; unsigned n = 44100 * 2; unsigned char h[44] = "RIFF....WAVEfmt \x10\0\0\0\1\0\1\0\x44\xac\0\0\x88\x58\1\0\2\0\x10\0data"; *(unsigned *) (h + 4) = n + 36; *(unsigned *) (h + 40) = n;
  NSMutableData *d = [NSMutableData dataWithBytes: h length: 44]; [d increaseLengthBy: n]; [d writeToURL: file atomically: YES];
  SystemSoundID one = 0, two = 0; OSStatus e = AudioServicesCreateSystemSoundID((CFURLRef) file, &one), f = AudioServicesCreateSystemSoundID((CFURLRef) file, &two);
  expect(!e && !f && one && two && one != two, "two sounds, two numbers", "status %d %d, numbers %u %u", (int) e, (int) f, (unsigned) one, (unsigned) two);
  SystemSoundID none = 0; e = AudioServicesCreateSystemSoundID((CFURLRef) [NSURL fileURLWithPath: @"/nowhere/at/all.wav"], &none); expect(e != 0, "a missing file is refused", "status 0, expected an error");
  __block double took = -1; NSDate *start = [NSDate date]; AudioServicesPlaySystemSoundWithCompletion(one, ^{ took = -[start timeIntervalSinceNow]; });
  waitFor(5, ^{ return (BOOL) (took >= 0); }); expect(took > 0.7, "the end comes after the second that it lasts", "%.3f s, expected 1", took);
  AudioServicesDisposeSystemSoundID(one); AudioServicesDisposeSystemSoundID(two); return finish();
} }

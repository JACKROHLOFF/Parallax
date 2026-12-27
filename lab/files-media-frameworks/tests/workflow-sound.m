// workflow-sound.m: what a recorder and converter does: write a tone as WAV, make an M4A of it, read that back and hear the same tone. No sound is played.
//   clang -o t workflow-sound.m -framework Foundation -framework CoreFoundation -framework AudioToolbox && ./t
#include "check.h"
#import <AudioToolbox/AudioToolbox.h>
#include <math.h>
enum { RATE = 44100, FRAMES = RATE };
static const char *code(OSStatus s) { static char t[24]; snprintf(t, sizeof t, "%d", (int)s); return t; }
static AudioStreamBasicDescription pcm(int channels, int bits, int real) {
  AudioStreamBasicDescription d = {0}; d.mSampleRate = RATE; d.mFormatID = kAudioFormatLinearPCM; d.mFormatFlags = kAudioFormatFlagIsPacked | (real ? kAudioFormatFlagIsFloat : kAudioFormatFlagIsSignedInteger);
  d.mChannelsPerFrame = channels; d.mBitsPerChannel = bits; d.mFramesPerPacket = 1; d.mBytesPerFrame = d.mBytesPerPacket = channels * bits / 8; return d;
}
static double strength(const float *s, int n, double hertz) { double a = 0, b = 0; for (int i = 0; i < n; i++) { a += s[i] * cos(2 * M_PI * hertz * i / RATE); b += s[i] * sin(2 * M_PI * hertz * i / RATE); } return 2 * sqrt(a * a + b * b) / n; }
static int readBack(NSURL *url, float *into, int most) {
  ExtAudioFileRef f = NULL; if (ExtAudioFileOpenURL((CFURLRef)url, &f)) return -1; AudioStreamBasicDescription want = pcm(1, 32, 1); if (ExtAudioFileSetProperty(f, kExtAudioFileProperty_ClientDataFormat, sizeof want, &want)) { ExtAudioFileDispose(f); return -2; }
  int have = 0; while (have < most) { UInt32 n = most - have > 4096 ? 4096 : most - have; AudioBufferList l = {1, {{1, n * 4, into + have}}}; if (ExtAudioFileRead(f, &n, &l) || !n) break; have += n; } ExtAudioFileDispose(f); return have;
}
int main(void) {
  @autoreleasepool {
    float *tone = calloc(FRAMES * 2, 4), *back = calloc(FRAMES * 2, 4); for (int i = 0; i < FRAMES; i++) tone[i] = 0.5f * sinf(2 * M_PI * 440 * i / RATE);
    struct { const char *file; AudioFileTypeID type; AudioStreamBasicDescription as; int off; } kinds[] = {{"tone.wav", kAudioFileWAVEType, pcm(1, 16, 0), 0}, {"tone.caf", kAudioFileCAFType, pcm(1, 32, 1), 0}, {"tone.m4a", kAudioFileM4AType, {RATE, kAudioFormatMPEG4AAC, 0, 0, 1024, 0, 1, 0, 0}, 4096}};
    for (int k = 0; k < 3; k++) {
      char name[80]; NSURL *url = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: [NSString stringWithUTF8String: kinds[k].file]]]; ExtAudioFileRef f = NULL; OSStatus s = ExtAudioFileCreateWithURL((CFURLRef)url, kinds[k].type, &kinds[k].as, NULL, kAudioFileFlags_EraseFile, &f);
      snprintf(name, sizeof name, "%s is begun", kinds[k].file); expect(!s && f, name, "error %s", code(s)); if (s || !f) continue;
      AudioStreamBasicDescription mine = pcm(1, 32, 1); s = ExtAudioFileSetProperty(f, kExtAudioFileProperty_ClientDataFormat, sizeof mine, &mine); snprintf(name, sizeof name, "%s takes plain samples", kinds[k].file); expect(!s, name, "error %s", code(s));
      for (int at = 0; !s && at < FRAMES; at += 4410) { AudioBufferList l = {1, {{1, 4410 * 4, tone + at}}}; s = ExtAudioFileWrite(f, 4410, &l); } snprintf(name, sizeof name, "%s is written", kinds[k].file); expect(!s, name, "error %s", code(s)); s = ExtAudioFileDispose(f); snprintf(name, sizeof name, "%s is ended", kinds[k].file); expect(!s, name, "error %s", code(s));
      int n = readBack(url, back, FRAMES * 2); snprintf(name, sizeof name, "%s has its length", kinds[k].file); expect(abs(n - FRAMES) <= kinds[k].off, name, "got %d frames, expected %d", n, FRAMES);
      double right = n > 30000 ? strength(back + 8820, 17640, 440) : 0, wrong = n > 30000 ? strength(back + 8820, 17640, 880) : 0; snprintf(name, sizeof name, "%s has the tone", kinds[k].file); expect(fabs(right - 0.5) < 0.03 && wrong < 0.02, name, "440 Hz at %.3f, 880 Hz at %.3f, expected 0.5 and 0", right, wrong);
    }
    [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
  }
  return finish();
}

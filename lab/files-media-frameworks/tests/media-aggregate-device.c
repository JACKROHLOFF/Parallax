// media-aggregate-device.c: an app joins the default speaker into a sound device of its own (private, so nobody else sees it) and takes it away again. AudioHardware.h: AudioHardwareCreateAggregateDevice. No sound is played.
//   clang -o t media-aggregate-device.c -framework CoreAudio -framework CoreFoundation && ./t
#include "check.h"
#include <CoreAudio/CoreAudio.h>
#include <CoreFoundation/CoreFoundation.h>
static CFStringRef uid(AudioObjectID d) { CFStringRef s = NULL; UInt32 n = sizeof s; AudioObjectPropertyAddress a = {kAudioDevicePropertyDeviceUID, kAudioObjectPropertyScopeGlobal, 0}; return AudioObjectGetPropertyData(d, &a, 0, NULL, &n, &s) ? NULL : s; }
int main(void) {
  AudioObjectID out = 0, made = 0; UInt32 n = sizeof out; AudioObjectPropertyAddress a = {kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal, 0}; AudioObjectGetPropertyData(kAudioObjectSystemObject, &a, 0, NULL, &n, &out);
  CFStringRef id = out ? uid(out) : NULL; if (!id) { printf("skipped: no speaker\n"); return 77; }
  const void *k[] = {CFSTR("uid")}, *v[] = {id}; CFDictionaryRef part = CFDictionaryCreate(NULL, k, v, 1, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks); CFArrayRef parts = CFArrayCreate(NULL, (const void **)&part, 1, &kCFTypeArrayCallBacks);
  int one = 1; CFNumberRef yes = CFNumberCreate(NULL, kCFNumberIntType, &one); const void *K[] = {CFSTR("name"), CFSTR("uid"), CFSTR("subdevices"), CFSTR("private")}, *V[] = {CFSTR("fmf"), CFSTR("com.example.fmf-aggregate"), parts, yes};
  CFDictionaryRef whole = CFDictionaryCreate(NULL, K, V, 4, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
  OSStatus s = AudioHardwareCreateAggregateDevice(whole, &made); expect(!s && made, "the device is made", "error %d, number %u", (int)s, (unsigned)made); if (!made) return finish();
  CFStringRef own = uid(made); expect(own && CFEqual(own, CFSTR("com.example.fmf-aggregate")), "under its own name", "another"); s = AudioHardwareDestroyAggregateDevice(made); expect(!s, "and taken away", "error %d", (int)s);
  return finish();
}

// layout: the speaker layout AUHAL and the sound device report, as Firefox asks for it: one description for each channel
#include <AudioToolbox/AudioComponent.h>
#include <AudioToolbox/AUComponent.h>
#include <AudioToolbox/AudioUnitProperties.h>
#include <CoreAudio/CoreAudio.h>
#include <stdio.h>
#include <stdlib.h>
static void show(const char *n, OSStatus e, UInt32 size, const AudioChannelLayout *l) { printf("%s: status %d size %u", n, (int) e, size); if (!e && l && size >= 12) { printf(" tag %x descriptions %u:", l->mChannelLayoutTag, l->mNumberChannelDescriptions); for (UInt32 i = 0; i < l->mNumberChannelDescriptions; i++) printf(" %u", l->mChannelDescriptions[i].mChannelLabel); } puts(""); }
int main(void) { AudioComponentDescription d = { kAudioUnitType_Output, kAudioUnitSubType_HALOutput, kAudioUnitManufacturer_Apple }; AudioComponent c = AudioComponentFindNext(0, &d); AudioUnit u; OSStatus e = AudioComponentInstanceNew(c, &u); if (e) { printf("new %d\n", (int) e); return 1; }
  AudioDeviceID dev = 0; UInt32 n = sizeof dev; AudioObjectPropertyAddress a = { kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal, 0 }; AudioObjectGetPropertyData(kAudioObjectSystemObject, &a, 0, 0, &n, &dev);
  e = AudioUnitSetProperty(u, kAudioOutputUnitProperty_CurrentDevice, kAudioUnitScope_Global, 0, &dev, sizeof dev); printf("device %u: %d\n", dev, (int) e);
  AudioObjectPropertyAddress p = { kAudioDevicePropertyPreferredChannelLayout, kAudioObjectPropertyScopeOutput, 0 }; n = 0; e = AudioObjectGetPropertyDataSize(dev, &p, 0, 0, &n); AudioChannelLayout *l = calloc(1, n + 64); if (!e) e = AudioObjectGetPropertyData(dev, &p, 0, 0, &n, l); show("device preferred", e, n, l);
  int ids[] = { kAudioDevicePropertyPreferredChannelLayout, kAudioUnitProperty_AudioChannelLayout }; for (int when = 0; when < 2; when++) { for (int i = 0; i < 2; i++) { Boolean w = 0; n = 0; e = AudioUnitGetPropertyInfo(u, ids[i], kAudioUnitScope_Output, 0, &n, &w); show(i ? "unit layout info" : "unit preferred info", e, n, 0); if (!e) { l = calloc(1, n + 64); e = AudioUnitGetProperty(u, ids[i], kAudioUnitScope_Output, 0, l, &n); show("  value", e, n, l); } } if (!when) printf("initialize %d\n", (int) AudioUnitInitialize(u)); }
  return 0; }

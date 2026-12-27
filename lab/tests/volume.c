// volume: the sound output's own volume (kHALOutputParam_Volume), which apps mute themselves with: what it says and what it does
#include <AudioToolbox/AudioToolbox.h>
#include <AudioUnit/AudioUnit.h>
#include <math.h>
#include <stdio.h>
#include <unistd.h>
static OSStatus play(void *unused, AudioUnitRenderActionFlags *flags, const AudioTimeStamp *time, UInt32 bus, UInt32 frames, AudioBufferList *data)
{
	static double phase;
	for (UInt32 f = 0; f < frames; f++, phase += 2 * M_PI * 440 / 48000)
		for (UInt32 b = 0; b < data->mNumberBuffers; b++)
			for (UInt32 c = 0; c < data->mBuffers[b].mNumberChannels; c++)
				((Float32 *)data->mBuffers[b].mData)[f * data->mBuffers[b].mNumberChannels + c] = 0.25 * sin(phase);
	return noErr;
}

int main(void)
{
	AudioComponentDescription wanted = { kAudioUnitType_Output, kAudioUnitSubType_HALOutput, kAudioUnitManufacturer_Apple, 0, 0 };
	AudioComponent component = AudioComponentFindNext(NULL, &wanted);
	AudioUnit unit;
	if (!component || AudioComponentInstanceNew(component, &unit)) { printf("no output unit\n"); return 1; }
	AudioStreamBasicDescription format = { 48000, kAudioFormatLinearPCM, kAudioFormatFlagsNativeFloatPacked, 8, 1, 8, 2, 32, 0 };
	AURenderCallbackStruct callback = { play, NULL };
	AudioUnitSetProperty(unit, kAudioUnitProperty_StreamFormat, kAudioUnitScope_Input, 0, &format, sizeof format);
	AudioUnitSetProperty(unit, kAudioUnitProperty_SetRenderCallback, kAudioUnitScope_Input, 0, &callback, sizeof callback);
	Float32 first = -1, value = -1;
	int wrong = AudioUnitGetParameter(unit, kHALOutputParam_Volume, kAudioUnitScope_Global, 0, &first) != noErr || first != 1;
	wrong += AudioUnitInitialize(unit) != noErr;
	wrong += AudioOutputUnitStart(unit) != noErr;
	const float steps[] = { 1, 0, 0.5, 1 }; // one second each; run.py records what comes out
	for (int i = 0; i < 4; i++) {
		wrong += AudioUnitSetParameter(unit, kHALOutputParam_Volume, kAudioUnitScope_Global, 0, steps[i], 0) != noErr;
		wrong += AudioUnitGetParameter(unit, kHALOutputParam_Volume, kAudioUnitScope_Global, 0, &value) != noErr || value != steps[i];
		usleep(1000000);
	}
	AudioOutputUnitStop(unit);
	printf("%d wrong, volume at first %g\n", wrong, first);
	return wrong != 0;
}

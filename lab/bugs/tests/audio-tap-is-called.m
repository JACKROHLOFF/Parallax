// Does a tap on an AVAudioNode get the sound that passes? Without a microphone or loudspeaker: the engine renders offline and the tap sits on the mixer.
// clang -fobjc-arc -framework Foundation -framework AVFAudio audio-tap-is-called.m -o t && ./t
// Exit 0: the tap got sound. 1: it didn't. 77 (SKIP): the engine couldn't be started at all.
#import <AVFAudio/AVFAudio.h>
#import <math.h>

int main(void) {
    @autoreleasepool {
        AVAudioEngine *engine = [AVAudioEngine new];
        AVAudioFormat *format = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:48000 channels:1];
        NSError *error = nil;
        if (![engine enableManualRenderingMode:AVAudioEngineManualRenderingModeOffline format:format maximumFrameCount:4096 error:&error]) { printf("SKIP %s\n", error.description.UTF8String); return 77; }
        AVAudioPlayerNode *player = [AVAudioPlayerNode new];
        [engine attachNode:player];
        [engine connect:player to:engine.mainMixerNode format:format];
        AVAudioPCMBuffer *tone = [[AVAudioPCMBuffer alloc] initWithPCMFormat:format frameCapacity:48000];
        tone.frameLength = 48000;
        for (int i = 0; i < 48000; i++) tone.floatChannelData[0][i] = 0.5f * sinf(i * 440 * 2 * (float)M_PI / 48000);
        __block int calls = 0; __block float loudest = 0;
        [engine.mainMixerNode installTapOnBus:0 bufferSize:4096 format:nil block:^(AVAudioPCMBuffer *b, AVAudioTime *when) {
            calls++;
            for (AVAudioFrameCount i = 0; b.floatChannelData && i < b.frameLength; i++) loudest = fmaxf(loudest, fabsf(b.floatChannelData[0][i]));
        }];
        if (![engine startAndReturnError:&error]) { printf("SKIP %s\n", error.description.UTF8String); return 77; }
        [player scheduleBuffer:tone completionHandler:nil];
        [player play];
        AVAudioPCMBuffer *out = [[AVAudioPCMBuffer alloc] initWithPCMFormat:engine.manualRenderingFormat frameCapacity:4096];
        float heard = 0;
        for (int i = 0; i < 10; i++) {
            [engine renderOffline:4096 toBuffer:out error:&error];
            for (AVAudioFrameCount k = 0; out.floatChannelData && k < out.frameLength; k++) heard = fmaxf(heard, fabsf(out.floatChannelData[0][k]));
        }
        [NSThread sleepForTimeInterval:0.5];
        BOOL good = calls > 0 && loudest > 0.1f;
        printf("%s tap calls=%d loudest=%.2f; the engine itself rendered %.2f\n", good ? "PASS" : "FAIL", calls, loudest, heard);
        return good ? 0 : 1;
    }
}

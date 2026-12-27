// Does Darling speak? There must be a voice, and a sentence must take longer than a moment. It says nothing about the sound itself.
// clang -fobjc-arc -framework Foundation -framework AVFAudio -framework AppKit speaking-takes-time.m -o t && ./t
// Exit 0: both ways of speaking have a voice and take time. 1: not.
#import <AppKit/AppKit.h>
#import <AVFAudio/AVFAudio.h>

@interface Ear : NSObject <AVSpeechSynthesizerDelegate>
@property double began, took;
@end
@implementation Ear
- (void)speechSynthesizer:(AVSpeechSynthesizer *)s didStartSpeechUtterance:(AVSpeechUtterance *)u { self.began = NSProcessInfo.processInfo.systemUptime; }
- (void)speechSynthesizer:(AVSpeechSynthesizer *)s didFinishSpeechUtterance:(AVSpeechUtterance *)u { self.took = NSProcessInfo.processInfo.systemUptime - self.began; }
@end

int main(void) {
    @autoreleasepool {
        int bad = 0;
        NSUInteger voices = AVSpeechSynthesisVoice.speechVoices.count;
        printf("%s voices: %lu\n", voices ? "ok" : "FAIL", (unsigned long)voices); bad |= !voices;
        Ear *ear = [Ear new]; ear.took = -1;
        AVSpeechSynthesizer *s = [AVSpeechSynthesizer new]; s.delegate = ear;
        [s speakUtterance:[AVSpeechUtterance speechUtteranceWithString:@"This sentence takes a second or two to say."]];
        NSDate *end = [NSDate dateWithTimeIntervalSinceNow:15];
        while (ear.took < 0 && end.timeIntervalSinceNow > 0) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
        printf("%s AVSpeechSynthesizer took %.2f s\n", ear.took > 0.5 ? "ok" : "FAIL", ear.took); bad |= !(ear.took > 0.5);
        BOOL began = [[[NSSpeechSynthesizer alloc] initWithVoice:nil] startSpeakingString:@"Hello."];
        printf("%s NSSpeechSynthesizer began: %d\n", began ? "ok" : "FAIL", began); bad |= !began;
        return bad;
    }
}

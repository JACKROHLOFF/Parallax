// What the names in ScreenCaptureKit are as strings: the keys of a frame's information, the error domain and the errors' texts.
// Build: xcrun clang -w -framework Foundation -framework ScreenCaptureKit screencapturekit-strings.m
#import <Foundation/Foundation.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#include <stdio.h>
#define SAY(x) printf("%s = %s\n", #x, [(id)(x) description].UTF8String)
int main(void) {
    @autoreleasepool {
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        SAY(SCStreamErrorDomain);
        SAY(SCStreamFrameInfoStatus); SAY(SCStreamFrameInfoDisplayTime); SAY(SCStreamFrameInfoScaleFactor); SAY(SCStreamFrameInfoContentScale); SAY(SCStreamFrameInfoContentRect);
        SAY(SCStreamFrameInfoBoundingRect); SAY(SCStreamFrameInfoScreenRect); SAY(SCStreamFrameInfoDirtyRects); SAY(SCStreamFrameInfoPresenterOverlayContentRect);
        for (int code = -3801; code >= -3825; code--) {
            NSError *e = [NSError errorWithDomain: SCStreamErrorDomain code: code userInfo: nil];
            printf("error %d: %s\n", code, e.localizedDescription.UTF8String);
        }
        SCStreamConfiguration *c = [[SCStreamConfiguration alloc] init];
        printf("a new configuration: %zu x %zu, minimumFrameInterval %lld/%d, pixelFormat %u, scalesToFit %d, preservesAspectRatio %d, showsCursor %d, queueDepth %ld, colorSpaceName %s, colorMatrix %s, "
               "sourceRect %s, destinationRect %s, capturesAudio %d, sampleRate %ld, channelCount %ld, excludesCurrentProcessAudio %d, streamName %s, ignoreShadowsDisplay %d, ignoreShadowsSingleWindow %d, "
               "captureResolution %ld, capturesShadowsOnly %d, shouldBeOpaque %d, ignoreGlobalClipDisplay %d, ignoreGlobalClipSingleWindow %d, presenterOverlayPrivacyAlertSetting %ld\n",
               c.width, c.height, c.minimumFrameInterval.value, c.minimumFrameInterval.timescale, (unsigned)c.pixelFormat, c.scalesToFit, c.preservesAspectRatio, c.showsCursor, (long)c.queueDepth,
               [(id)c.colorSpaceName description].UTF8String ?: "nil", [(id)c.colorMatrix description].UTF8String ?: "nil", NSStringFromRect(c.sourceRect).UTF8String, NSStringFromRect(c.destinationRect).UTF8String,
               c.capturesAudio, (long)c.sampleRate, (long)c.channelCount, c.excludesCurrentProcessAudio, c.streamName.UTF8String ?: "nil", c.ignoreShadowsDisplay, c.ignoreShadowsSingleWindow,
               (long)c.captureResolution, c.capturesShadowsOnly, c.shouldBeOpaque, c.ignoreGlobalClipDisplay, c.ignoreGlobalClipSingleWindow, (long)c.presenterOverlayPrivacyAlertSetting);
        CGColorRef background = c.backgroundColor;
        printf("its background colour: %s\n", background ? [NSString stringWithFormat: @"%@", CGColorSpaceCopyName(CGColorGetColorSpace(background))].UTF8String : "none");
        if (background) for (size_t i = 0; i < CGColorGetNumberOfComponents(background); i++) printf("  %g\n", CGColorGetComponents(background)[i]);
    }
    return 0;
}

// CGDisplayStream: with and without a queue, sizes and formats that can't be, what a frame brings (use count, size, format, whether the same surface comes again), what stopping and starting twice answer.
// Build: xcrun clang -w -mmacosx-version-min=14.0 -framework CoreGraphics -framework IOSurface -framework Foundation display-stream-details.m   (needs the permission to record the screen; nothing of what is seen is printed)
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#include <stdio.h>
typedef void (^Frame)(CGDisplayStreamFrameStatus, uint64_t, IOSurfaceRef, CGDisplayStreamUpdateRef);
static const char *fourcc(OSType t) { static char s[5]; s[0] = t >> 24; s[1] = t >> 16; s[2] = t >> 8; s[3] = t; s[4] = 0; return s; }
int main(void) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        printf("macOS %s\nmay record the screen: %d\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String, CGPreflightScreenCaptureAccess());
        dispatch_queue_t queue = dispatch_queue_create("frames", NULL); CGDirectDisplayID main = CGMainDisplayID(); Frame none = ^(CGDisplayStreamFrameStatus s, uint64_t t, IOSurfaceRef f, CGDisplayStreamUpdateRef u) {};
        struct { const char *what; CGDirectDisplayID d; size_t w, h; int32_t f; BOOL q, handler; } made[] = {{"ordinary", main, 64, 64, 'BGRA', YES, YES}, {"no queue", main, 64, 64, 'BGRA', NO, YES}, {"no handler", main, 64, 64, 'BGRA', YES, NO}, {"no width", main, 0, 64, 'BGRA', YES, YES}, {"no height", main, 64, 0, 'BGRA', YES, YES},
            {"huge", main, 100000, 100000, 'BGRA', YES, YES}, {"format l10r", main, 64, 64, 'l10r', YES, YES}, {"format 420v", main, 64, 64, '420v', YES, YES}, {"format 420f", main, 64, 64, '420f', YES, YES}, {"format RGBA", main, 64, 64, 'RGBA', YES, YES}, {"format 0", main, 64, 64, 0, YES, YES}, {"display 0", 0, 64, 64, 'BGRA', YES, YES}, {"display 12345", 12345, 64, 64, 'BGRA', YES, YES}};
        for (int i = 0; i < sizeof made / sizeof *made; i++) {
            CGDisplayStreamRef s = NULL; @try { s = CGDisplayStreamCreateWithDispatchQueue(made[i].d, made[i].w, made[i].h, made[i].f, NULL, made[i].q ? queue : NULL, made[i].handler ? none : NULL); } @catch (NSException *x) { printf("raises %s\n", x.reason.UTF8String); }
            CFRunLoopSourceRef source = s ? CGDisplayStreamGetRunLoopSource(s) : NULL;
            printf("made %s: %s, run loop source %s\n", made[i].what, s ? "a stream" : "NULL", source ? "yes" : "NULL");
        }
        CGDisplayStreamRef loop = CGDisplayStreamCreate(main, 64, 64, 'BGRA', NULL, none); printf("for a run loop: %s, source %s\n", loop ? "a stream" : "NULL", loop && CGDisplayStreamGetRunLoopSource(loop) ? "yes" : "NULL");
        // frames
        for (int hold = 0; hold < 2; hold++) {
            __block int frames = 0, stopped = 0, again = 0; __block BOOL on = YES; NSMutableArray *seen = [NSMutableArray array]; NSMutableString *said = [NSMutableString string];
            CGDisplayStreamRef s = CGDisplayStreamCreateWithDispatchQueue(main, 64, 48, 'BGRA', (CFDictionaryRef)@{(id)kCGDisplayStreamMinimumFrameTime: @0, (id)kCGDisplayStreamQueueDepth: @3}, queue, ^(CGDisplayStreamFrameStatus st, uint64_t t, IOSurfaceRef f, CGDisplayStreamUpdateRef u) {
                if (st == kCGDisplayStreamFrameStatusStopped) { stopped++; [said appendFormat: @"  stopped: surface %s, update %s\n", f ? "yes" : "NULL", u ? "yes" : "NULL"]; return; }
                frames++; if (f) { uint32_t id = IOSurfaceGetID(f); if ([seen containsObject: @(id)]) again++; else [seen addObject: @(id)]; }
                if (frames <= 4) { size_t n = 0; const CGRect *r = CGDisplayStreamUpdateGetRects(u, kCGDisplayStreamUpdateDirtyRects, &n);
                    [said appendFormat: @"  frame %d: status %d, use count %d, in use %d, %zu x %zu, %zu a row, %zu a pixel, %s, planes %zu, dirty %zu%@, dropped %zu, time %s\n", frames, st, f ? IOSurfaceGetUseCount(f) : -1, f ? IOSurfaceIsInUse(f) : -1, f ? IOSurfaceGetWidth(f) : 0, f ? IOSurfaceGetHeight(f) : 0, f ? IOSurfaceGetBytesPerRow(f) : 0, f ? IOSurfaceGetBytesPerElement(f) : 0,
                        f ? fourcc(IOSurfaceGetPixelFormat(f)) : "-", f ? IOSurfaceGetPlaneCount(f) : 0, n, frames == 1 && n ? [NSString stringWithFormat: @" first %g %g %g %g", r[0].origin.x, r[0].origin.y, r[0].size.width, r[0].size.height] : @"", CGDisplayStreamUpdateGetDropCount(u), t ? "yes" : "0"]; }
                if (hold && f && on) { IOSurfaceIncrementUseCount(f); }
            });
            printf("== frames, %s\nstart: %d\n", hold ? "each held by its use count" : "none held", CGDisplayStreamStart(s)); printf("start again: %d\n", CGDisplayStreamStart(s));
            usleep(2500000); int before = frames; printf("stop: %d\n", CGDisplayStreamStop(s)); printf("stop again: %d\n", CGDisplayStreamStop(s)); usleep(500000);
            __block NSString *all; dispatch_sync(queue, ^{ all = [said copy]; }); printf("%s  frames in 2.5 s: %s, surfaces: %lu%s; told of the stop %d times; a frame after the stop %d\n", all.UTF8String, before == 0 ? "none" : before < 3 ? "one or two" : "several", (unsigned long)seen.count, again ? ", some of them again" : "", stopped, frames > before);
        }
        printf("start nothing %d, stop nothing %d\n", CGDisplayStreamStart(NULL), CGDisplayStreamStop(NULL));
    }
    return 0;
}

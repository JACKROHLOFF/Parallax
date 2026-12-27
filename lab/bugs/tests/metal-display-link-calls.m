// Does CAMetalDisplayLink call its delegate, with a drawable? macOS does, about once per frame.
// clang -fobjc-arc -framework Foundation -framework Metal -framework QuartzCore -framework AppKit metal-display-link-calls.m -o t && ./t
// Exit 0: called with a drawable. 1: never called, or without one. 77 (SKIP): no Metal device.
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>

@interface Counter : NSObject <CAMetalDisplayLinkDelegate>
@property int calls, drawables;
@end
@implementation Counter
- (void)metalDisplayLink:(CAMetalDisplayLink *)link needsUpdate:(CAMetalDisplayLinkUpdate *)update {
    self.calls++;
    if (update.drawable != nil) self.drawables++;
}
@end

int main(void) {
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        if (device == nil) { printf("SKIP no Metal device\n"); return 77; }
        [NSApplication sharedApplication];
        NSWindow *window = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 200, 200) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        CAMetalLayer *layer = [CAMetalLayer layer];
        layer.device = device;
        layer.drawableSize = CGSizeMake(200, 200);
        window.contentView.layer = layer;
        window.contentView.wantsLayer = YES;
        [window orderFrontRegardless];
        Counter *counter = [Counter new];
        CAMetalDisplayLink *link = [[CAMetalDisplayLink alloc] initWithMetalLayer:layer];
        link.delegate = counter;
        [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
        [NSRunLoop.mainRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:2]];
        [link invalidate];
        printf("%s calls=%d drawables=%d in 2 s\n", counter.drawables ? "PASS" : "FAIL", counter.calls, counter.drawables);
        return counter.drawables ? 0 : 1;
    }
}

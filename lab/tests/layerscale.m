// layerscale: layers and views side by side on a double-resolution screen, to see which of them are sharp. The left column
// says its scale itself, as apps do; the middle one says nothing; the right one belongs to views. Lines SCALE: what each is told.
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#import <MetalKit/MetalKit.h>
#import <QuartzCore/QuartzCore.h>
#include <stdio.h>

static CALayer *root;
static NSString *const Words = @"Sharp text 1234 ßäöü";

@interface Painter : NSObject <CALayerDelegate>
@end
@implementation Painter
- (void) drawLayer: (CALayer *) layer inContext: (CGContextRef) context {
    printf("SCALE %s: context %g, layer %g\n", [layer.name UTF8String], fabs(CGContextGetCTM(context).a), layer.contentsScale);
    [NSGraphicsContext saveGraphicsState];
    [NSGraphicsContext setCurrentContext: [NSGraphicsContext graphicsContextWithGraphicsPort: context flipped: NO]];
    [Words drawAtPoint: NSMakePoint(4, 4) withAttributes: @{NSFontAttributeName: [NSFont systemFontOfSize: 13]}];
    [NSGraphicsContext restoreGraphicsState];
    CGContextSetLineWidth(context, 1);
    CGContextStrokeEllipseInRect(context, CGRectMake(150, 4, 30, 18));
}
- (id<CAAction>) actionForLayer: (CALayer *) layer forKey: (NSString *) event { return (id<CAAction>) [NSNull null]; }
@end

// Draws itself in its own layer, which -makeBackingLayer made.
@interface PaintedLayer : CALayer
@end
@implementation PaintedLayer
- (void) drawInContext: (CGContextRef) context { [[Painter new] drawLayer: self inContext: context]; }
@end
@interface LayerView : NSView
@end
@implementation LayerView
- (CALayer *) makeBackingLayer { PaintedLayer *layer = [PaintedLayer layer]; layer.name = @"own layer of a view"; return layer; }
@end

@interface PictureView : NSView
@end
@implementation PictureView
- (BOOL) wantsUpdateLayer { return YES; }
- (void) updateLayer {
    CGFloat scale = self.window.backingScaleFactor;
    CGContextRef context = CGBitmapContextCreate(NULL, 100 * scale, 26 * scale, 8, 0, CGColorSpaceCreateDeviceRGB(), kCGImageAlphaPremultipliedFirst);
    CGContextScaleCTM(context, scale, scale);
    CGContextStrokeEllipseInRect(context, CGRectMake(4, 4, 60, 18));
    self.layer.contents = (id) CGBitmapContextCreateImage(context);
    self.layer.contentsGravity = kCAGravityLeft;
    printf("SCALE view that sets a picture: layer %g, window %g\n", self.layer.contentsScale, scale);
}
@end

@interface MetalView : NSView
@end
@implementation MetalView
- (CALayer *) makeBackingLayer { CAMetalLayer *layer = [CAMetalLayer layer]; layer.device = MTLCreateSystemDefaultDevice(); return layer; }
@end

static void place(CALayer *layer, NSString *name, int column, int row, CGFloat scale) {
    layer.name = name;
    layer.frame = CGRectMake(12 + column * 212, 300 - 12 - 40 * (row + 1), 200, 32);
    layer.backgroundColor = CGColorCreateGenericRGB(1, 1, 1, 1);
    if (scale > 0) layer.contentsScale = scale;
    [root addSublayer: layer];
}

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular];
    NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 648, 300) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    window.title = @"Layers";
    NSView *content = window.contentView; content.wantsLayer = YES; root = content.layer; root.backgroundColor = CGColorCreateGenericRGB(.9, .93, .96, 1);
    Painter *painter = [Painter new];
    CGFloat scale = window.backingScaleFactor;
    for (int column = 0; column < 2; column++) {
        CGFloat own = column == 0 ? scale : 0;
        CATextLayer *text = [CATextLayer layer]; text.string = Words; text.fontSize = 13; text.font = [NSFont systemFontOfSize: 13]; text.foregroundColor = CGColorCreateGenericRGB(0, 0, 0, 1);
        place(text, @"text layer", column, 0, own);
        CALayer *drawn = [CALayer layer]; drawn.delegate = painter; place(drawn, column ? @"drawn layer, scale not said" : @"drawn layer", column, 1, own); [drawn setNeedsDisplay];
        CAShapeLayer *shape = [CAShapeLayer layer]; shape.path = CGPathCreateWithEllipseInRect(CGRectMake(6, 4, 188, 24), NULL); shape.strokeColor = CGColorCreateGenericRGB(0, 0, 0, 1); shape.fillColor = NULL; shape.lineWidth = 1;
        place(shape, @"shape layer", column, 2, own);
        CAGradientLayer *gradient = [CAGradientLayer layer]; gradient.colors = @[(id) CGColorCreateGenericRGB(.2, .4, .9, 1), (id) CGColorCreateGenericRGB(.9, .4, .2, 1)]; gradient.cornerRadius = 12; gradient.borderWidth = 1; gradient.borderColor = CGColorCreateGenericRGB(0, 0, 0, 1);
        place(gradient, @"gradient layer", column, 3, own);
    }
    NSRect (^at)(int) = ^(int row) { return NSMakeRect(12 + 2 * 212, 300 - 12 - 40 * (row + 1), 200, 32); };
    NSTextField *label = [NSTextField labelWithString: Words]; label.font = [NSFont systemFontOfSize: 13]; label.frame = at(0); [content addSubview: label];
    LayerView *own = [[LayerView alloc] initWithFrame: at(1)]; own.wantsLayer = YES; [content addSubview: own]; [own.layer setNeedsDisplay];
    PictureView *picture = [[PictureView alloc] initWithFrame: at(2)]; picture.wantsLayer = YES; [content addSubview: picture]; picture.needsDisplay = YES;
    MetalView *metal = [[MetalView alloc] initWithFrame: at(4)]; metal.wantsLayer = YES; [content addSubview: metal];
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    MTKView *kit = device ? [[MTKView alloc] initWithFrame: at(5) device: device] : nil; kit.paused = YES; if (kit) [content addSubview: kit];
    [window makeKeyAndOrderFront: nil];
    [NSTimer scheduledTimerWithTimeInterval: 1.5 repeats: NO block: ^(NSTimer *t) {
        CAMetalLayer *layer = (CAMetalLayer *) metal.layer;
        printf("SCALE window %g, content layer %g, own layer %g, picture view %g\n", window.backingScaleFactor, root.contentsScale, own.layer.contentsScale, picture.layer.contentsScale);
        printf("SCALE Metal layer of 200x32: scale %g, drawable %gx%g; MTKView: drawable %gx%g\n", layer.contentsScale, layer.drawableSize.width, layer.drawableSize.height, kit.drawableSize.width, kit.drawableSize.height);
        fflush(stdout);
    }];
    [NSApp run];
} return 0; }

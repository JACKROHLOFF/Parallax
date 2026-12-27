// gallery.m: what Core Animation can do to a layer, in one window, to look at: shadows, masks, see-through groups, 3D.
// ARCHS=arm64 TAG=x ./suite/swiftapp.sh .../gallery.m "wait 1" "photo all"
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>

static CGColorRef rgba(CGFloat r, CGFloat g, CGFloat b, CGFloat a) {
    CGFloat c[] = {r, g, b, a};
    CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
    CGColorRef color = CGColorCreate(space, c);
    CGColorSpaceRelease(space);
    return (CGColorRef) [(id) color autorelease];
}

static CALayer *box(CGFloat x, CGFloat y, CGFloat w, CGFloat h, CGColorRef color) {
    CALayer *layer = [CALayer layer];
    [layer setFrame: CGRectMake(x, y, w, h)];
    [layer setBackgroundColor: color];
    return layer;
}

static CGPathRef star(CGRect r) {
    CGMutablePathRef path = CGPathCreateMutable();
    for (int i = 0; i < 10; i++) {
        double a = M_PI / 2 + i * M_PI / 5, d = (i % 2 ? 0.42 : 1) * CGRectGetWidth(r) / 2;
        CGFloat x = CGRectGetMidX(r) + d * cos(a), y = CGRectGetMidY(r) + d * sin(a);
        i == 0 ? CGPathMoveToPoint(path, NULL, x, y) : CGPathAddLineToPoint(path, NULL, x, y);
    }
    CGPathCloseSubpath(path);
    return (CGPathRef) [(id) path autorelease];
}

static CAGradientLayer *gradient(CGRect frame, CGColorRef a, CGColorRef b) {
    CAGradientLayer *layer = [CAGradientLayer layer];
    [layer setFrame: frame];
    [layer setColors: [NSArray arrayWithObjects: (id) a, (id) b, nil]];
    return layer;
}

static CATextLayer *text(NSString *string, CGRect frame, CGFloat size, CGColorRef color) {
    CATextLayer *layer = [CATextLayer layer];
    [layer setFrame: frame];
    [layer setString: string];
    [layer setFontSize: size];
    [layer setForegroundColor: color];
    [layer setAlignmentMode: kCAAlignmentCenter];
    return layer;
}

@interface Gallery : NSObject <NSApplicationDelegate> {
    NSWindow *_window;
}
@end

@implementation Gallery

// A cell of 170 x 190 with a name under it; what it shows lies in 0,0 to 170,160.
- (CALayer *) cell: (int) i named: (NSString *) name in: (NSView *) content {
    NSView *view = [[[NSView alloc] initWithFrame: NSMakeRect(20 + (i % 5) * 176, 250 - (i / 5) * 210, 170, 160)] autorelease];
    [view setWantsLayer: YES];
    [content addSubview: view];
    NSTextField *label = [NSTextField labelWithString: name];
    [label setAlignment: NSTextAlignmentCenter];
    [label setFrame: NSMakeRect(20 + (i % 5) * 176, 226 - (i / 5) * 210, 170, 18)];
    [content addSubview: label];
    return [view layer];
}

- (void) applicationDidFinishLaunching: (NSNotification *) note {
    _window = [[NSWindow alloc] initWithContentRect: NSMakeRect(80, 80, 910, 430)
                                          styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskClosable
                                            backing: NSBackingStoreBuffered
                                              defer: NO];
    [_window setTitle: @"Layers"];
    NSView *content = [_window contentView];
    [content setWantsLayer: YES];
    CGColorRef white = rgba(1, 1, 1, 1), black = rgba(0, 0, 0, 1), blue = rgba(0.2, 0.45, 0.95, 1), pink = rgba(0.95, 0.3, 0.5, 1);
    [[content layer] setBackgroundColor: rgba(0.93, 0.94, 0.96, 1)];
    CALayer *cell, *layer;

    // A view's own shadow, as an app gives a card.
    [self cell: 0 named: @"a view's shadow" in: content];
    NSView *card = [[[NSView alloc] initWithFrame: NSMakeRect(45, 280, 120, 100)] autorelease];
    [card setWantsLayer: YES];
    [[card layer] setBackgroundColor: white];
    [[card layer] setCornerRadius: 14];
    NSShadow *shadow = [[NSShadow new] autorelease];
    [shadow setShadowOffset: NSMakeSize(0, -5)];
    [shadow setShadowBlurRadius: 9];
    [shadow setShadowColor: [NSColor colorWithDeviceWhite: 0 alpha: 0.45]];
    [card setShadow: shadow];
    [content addSubview: card];

    cell = [self cell: 1 named: @"a star cut by a mask" in: content];
    layer = gradient(CGRectMake(15, 10, 140, 140), blue, pink);
    CAShapeLayer *shape = [CAShapeLayer layer];
    [shape setFrame: [layer bounds]];
    [shape setPath: star(CGRectMake(5, 5, 130, 130))];
    [layer setMask: shape];
    [cell addSublayer: layer];

    // Without a group the overlap would show both colours, and the stripes through them unevenly.
    cell = [self cell: 2 named: @"half see-through group" in: content];
    for (int i = 0; i < 8; i++)
        [cell addSublayer: box(10, 12 + i * 18, 150, 8, rgba(0.6, 0.65, 0.7, 1))];
    layer = box(20, 15, 130, 130, NULL);
    [layer addSublayer: box(0, 40, 90, 90, blue)];
    [layer addSublayer: box(40, 0, 90, 90, pink)];
    [layer setOpacity: 0.5];
    [cell addSublayer: layer];

    // The shadow of what the layer shows: its letters.
    cell = [self cell: 3 named: @"letters with a shadow" in: content];
    layer = text(@"Aa", CGRectMake(10, 25, 150, 110), 88, blue);
    [layer setShadowOpacity: 0.6];
    [layer setShadowRadius: 4];
    [layer setShadowOffset: CGSizeMake(4, -6)];
    [cell addSublayer: layer];

    // As in https://developer.apple.com/documentation/quartzcore/calayer/shadowpath: an ellipse under a box.
    cell = [self cell: 4 named: @"a shadow path" in: content];
    layer = box(40, 45, 90, 90, pink);
    CGPathRef ellipse = CGPathCreateWithEllipseInRect(CGRectMake(-15, -18, 120, 22), NULL);
    [layer setShadowPath: ellipse];
    CGPathRelease(ellipse);
    [layer setShadowOpacity: 0.55];
    [layer setShadowRadius: 5];
    [layer setShadowOffset: CGSizeZero];
    [cell addSublayer: layer];

    CATransform3D eye = CATransform3DIdentity;
    eye.m34 = -1.0 / 400;
    cell = [self cell: 5 named: @"turned in space" in: content];
    [cell setSublayerTransform: eye];
    layer = gradient(CGRectMake(20, 20, 130, 120), pink, blue);
    [layer addSublayer: text(@"3D", CGRectMake(0, 25, 130, 70), 56, white)];
    [layer setTransform: CATransform3DMakeRotation(M_PI / 3.2, 0, 1, 0)];
    [cell addSublayer: layer];

    cell = [self cell: 6 named: @"a cube" in: content];
    [cell setSublayerTransform: eye];
    CATransformLayer *cube = [CATransformLayer layer];
    [cube setFrame: CGRectMake(45, 40, 80, 80)];
    CGColorRef colors[6] = {blue, pink, rgba(0.98, 0.75, 0.2, 1), rgba(0.3, 0.75, 0.45, 1), rgba(0.55, 0.4, 0.85, 1), rgba(0.4, 0.8, 0.9, 1)};
    for (int i = 0; i < 6; i++) {
        CALayer *side = box(0, 0, 80, 80, colors[i]);
        CATransform3D t = i < 4 ? CATransform3DMakeRotation(i * M_PI / 2, 0, 1, 0) : CATransform3DMakeRotation(i == 4 ? M_PI / 2 : -M_PI / 2, 1, 0, 0);
        [side setTransform: CATransform3DTranslate(t, 0, 0, 40)];
        [side addSublayer: text([NSString stringWithFormat: @"%d", i + 1], CGRectMake(0, 12, 80, 56), 44, white)];
        [cube addSublayer: side];
    }
    [cube setTransform: CATransform3DRotate(CATransform3DMakeRotation(0.55, 1, 0, 0), 0.7, 0, 1, 0)];
    [cell addSublayer: cube];

    // Made from left to right; the middle one is nearest and covers its neighbours.
    cell = [self cell: 7 named: @"nearest in front" in: content];
    [cell setSublayerTransform: eye];
    for (int i = 0; i < 5; i++) {
        CALayer *panel = gradient(CGRectMake(12 + i * 24, 35, 50, 90), colors[i], rgba(1, 1, 1, 1));
        CATransform3D t = CATransform3DMakeTranslation(0, 0, -45 * abs(i - 2));
        [panel setTransform: CATransform3DRotate(t, (2 - i) * 0.5, 0, 1, 0)];
        [panel setBorderWidth: 1];
        [panel setBorderColor: rgba(0, 0, 0, 0.35)];
        [cell addSublayer: panel];
    }

    // A round picture with a rim: the shadow is thrown by the layer around it, which doesn't cut.
    cell = [self cell: 8 named: @"a round picture" in: content];
    CALayer *around = box(30, 25, 110, 110, NULL);
    layer = gradient(CGRectMake(0, 0, 110, 110), rgba(0.98, 0.75, 0.2, 1), pink);
    [layer addSublayer: box(25, 20, 60, 22, white)];
    [layer addSublayer: box(45, 60, 60, 60, blue)];
    [layer setCornerRadius: 55];
    [layer setMasksToBounds: YES];
    [layer setBorderWidth: 4];
    [layer setBorderColor: white];
    [around addSublayer: layer];
    [around setShadowOpacity: 0.5];
    [around setShadowRadius: 6];
    [around setShadowOffset: CGSizeMake(0, -4)];
    [cell addSublayer: around];

    cell = [self cell: 9 named: @"text that fades out" in: content];
    layer = text(@"Text that runs on", CGRectMake(0, 60, 170, 40), 26, black);
    [(CATextLayer *) layer setAlignmentMode: kCAAlignmentLeft];
    CAGradientLayer *fade = gradient([layer bounds], black, rgba(0, 0, 0, 0));
    [fade setStartPoint: CGPointMake(0.4, 0.5)];
    [fade setEndPoint: CGPointMake(1, 0.5)];
    [layer setMask: fade];
    [cell addSublayer: layer];

    [_window makeKeyAndOrderFront: nil];
    printf("ready\n");
    fflush(stdout);
}

- (BOOL) applicationShouldTerminateAfterLastWindowClosed: (NSApplication *) app {
    return YES;
}

@end

int main(void) {
    NSAutoreleasePool *pool = [NSAutoreleasePool new];
    NSApplication *app = [NSApplication sharedApplication];
    [app setActivationPolicy: NSApplicationActivationPolicyRegular];
    [app setDelegate: [Gallery new]];
    [app run];
    [pool drain];
    return 0;
}

// layercontexts: the layer trees of a window that only show pictures share a GL context; one with an OpenGL layer has its own
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <OpenGL/OpenGL.h>
#include <stdio.h>
#define TREES 40
#define SIDE 20
static CFMutableSetRef pictures, drawing;  // the contexts that were current while layers of each kind were drawn
static int drawn[TREES], glFrames;
// A layer is laid out and filled during the pass that draws its tree, with that pass's context current.
@interface Tree : CALayer { @public int number; }
@end
@implementation Tree
- (void)note { CGLContextObj c = CGLGetCurrentContext(); if (c) CFSetAddValue(pictures, c); drawn[number]++; }
- (void)layoutSublayers { [super layoutSublayers]; [self note]; }
- (void)drawInContext:(CGContextRef)c { CGContextSetRGBFillColor(c, (number * 37 % 256) / 255., (number * 91 % 256) / 255., (number * 53 % 256) / 255., 1); CGContextFillRect(c, self.bounds); [self note]; }
@end
@interface Drawing : CAOpenGLLayer
@end
@implementation Drawing
- (void)drawInCGLContext:(CGLContextObj)c pixelFormat:(CGLPixelFormatObj)f forLayerTime:(CFTimeInterval)t displayTime:(const CVTimeStamp *)s {
	glClearColor(1, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); CFSetAddValue(drawing, c); glFrames++; [super drawInCGLContext:c pixelFormat:f forLayerTime:t displayTime:s]; }
@end
static void spin(double seconds) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow:seconds]; NSEvent *e;
	while ((e = [NSApp nextEventMatchingMask:NSAnyEventMask untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
static NSView *view(NSWindow *w, NSRect r, CALayer *layer) { NSView *v = [[[NSView alloc] initWithFrame:r] autorelease]; layer.frame = NSRectToCGRect([v bounds]); [v setLayer:layer]; [v setWantsLayer:YES]; [[w contentView] addSubview:v]; [layer setNeedsDisplay]; [layer setNeedsLayout]; return v; }
int main(void) { @autoreleasepool { [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular]; [NSApp finishLaunching];
	pictures = CFSetCreateMutable(NULL, 0, NULL); drawing = CFSetCreateMutable(NULL, 0, NULL);
	NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, TREES / 4 * SIDE + 100, 4 * SIDE) styleMask:NSTitledWindowMask backing:NSBackingStoreBuffered defer:NO];
	NSMutableArray *views = [NSMutableArray array]; NSDate *begin = [NSDate date];
	for (int i = 0; i < TREES; i++) { Tree *t = [Tree layer]; t->number = i; [views addObject:view(w, NSMakeRect(i / 4 * SIDE, i % 4 * SIDE, SIDE, SIDE), t)]; }
	[w makeKeyAndOrderFront:nil]; spin(1.5); int missing = 0; for (int i = 0; i < TREES; i++) missing += !drawn[i]; long shared = CFSetGetCount(pictures);
	printf("%d trees: %d not drawn, %ld context(s), %.1f s\n", TREES, missing, shared, -[begin timeIntervalSinceNow]);
	// An OpenGL layer that joins a tree of pictures: the tree changes to a context of its own and is drawn again there.
	Tree *joined = (Tree *) [[views objectAtIndex:0] layer]; Drawing *gl = [Drawing layer]; gl.frame = CGRectMake(5, 5, 10, 10); gl.asynchronous = NO; [joined addSublayer:gl]; [gl setNeedsDisplay]; [joined setNeedsLayout]; spin(1);
	long after = CFSetGetCount(pictures); printf("with an OpenGL layer in one: %ld contexts, %d frame(s), the layer's own one is another: %s\n", after, glFrames, CFSetGetCount(drawing) == 1 ? "yes" : "no");
	// Trees that go away leave nothing behind for the ones that stay.
	for (int i = 1; i < TREES; i += 2) [[views objectAtIndex:i] removeFromSuperview]; memset(drawn, 0, sizeof drawn);
	for (int i = 0; i < TREES; i += 2) { [[[views objectAtIndex:i] layer] setNeedsDisplay]; [[[views objectAtIndex:i] layer] setNeedsLayout]; } spin(1); int stale = 0; for (int i = 0; i < TREES; i += 2) stale += !drawn[i];
	printf("after half of them left: %d not drawn, %ld contexts\n", stale, (long) CFSetGetCount(pictures));
	BOOL good = !missing && shared == 1 && after == 2 && glFrames > 0 && CFSetGetCount(drawing) == 1 && !stale && CFSetGetCount(pictures) == 2;
	printf("%s\n", good ? "GOOD" : "WRONG"); [w close]; return !good; } }

// Time to draw trees of layers with CARenderer: flat rows, nested, round clips. One line at the end.
#import <AppKit/AppKit.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/gl.h>
#import <QuartzCore/QuartzCore.h>
#include <stdio.h>
#include <mach/mach_time.h>
#define W 400
#define H 400
static double ms(void) { static mach_timebase_info_data_t b; if (!b.denom) mach_timebase_info(&b); return mach_absolute_time() * 1e-6 * b.numer / b.denom; }
static CALayer *tree(int kind) {
    CALayer *root = [CALayer layer]; root.anchorPoint = CGPointZero; root.bounds = CGRectMake(0, 0, W, H);
    CGColorRef c = CGColorCreateGenericRGB(1, 0.5, 0, 0.9), d = CGColorCreateGenericRGB(0, 0.5, 1, 1);
    CALayer *at = root;
    for (int i = 0; i < (kind == 2 ? 40 : 1000); i++) {
        CALayer *l = [CALayer layer]; l.bounds = CGRectMake(0, 0, 30, 20); l.position = CGPointMake(15 + i * 37 % 370, 10 + i * 23 % 380);
        l.backgroundColor = i % 2 ? c : d;
        if (kind == 1 && i % 10) { l.position = CGPointMake(16, 11); }
        if (kind == 1 && i % 10 == 0) at = root;
        if (kind == 2) { l.cornerRadius = 5; l.masksToBounds = YES; CALayer *in = [CALayer layer]; in.frame = CGRectMake(0, 0, 30, 20); in.backgroundColor = d; [l addSublayer: in]; }
        [at addSublayer: l]; if (kind == 1) at = l;
    }
    return root;
}
int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(0, 0, W, H) styleMask: 0 backing: NSBackingStoreBuffered defer: NO];
        NSOpenGLView *v = [[NSOpenGLView alloc] initWithFrame: NSMakeRect(0, 0, W, H)]; [w setContentView: v]; [v lockFocus];
        glViewport(0, 0, W, H); glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0, W, 0, H, -1, 1); glMatrixMode(GL_MODELVIEW);
        CARenderer *r = [CARenderer rendererWithCGLContext: [[v openGLContext] CGLContextObj] options: nil]; r.bounds = CGRectMake(0, 0, W, H);
        double best[3];
        for (int kind = 0; kind < 3; kind++) {
            r.layer = tree(kind); best[kind] = 1e9;
            for (int i = 0; i < 60; i++) { @autoreleasepool { double t = ms(); [r render]; glFinish(); t = ms() - t; if (t < best[kind]) best[kind] = t; } }
        }
        printf("best of 60: 1000 flat %.3f ms, 1000 nested %.3f ms, 40 round clips %.3f ms\n", best[0], best[1], best[2]);
    }
    return 0;
}

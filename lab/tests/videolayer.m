// videolayer: video surfaces (one plane of luma, one of chroma) as a layer's contents, in every format and colour matrix
#define GL_GLEXT_PROTOTYPES 1
#define GL_SILENCE_DEPRECATION 1
#import <Foundation/Foundation.h>
#import <QuartzCore/QuartzCore.h>
#import <IOSurface/IOSurface.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/gl.h>
#import <OpenGL/glext.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
@interface CARenderer (UpdateRect)
- (void)addUpdateRect:(CGRect)rect;
@end
#define SIZE 400
#define W 320
#define H 240
#define CELL 40
static CGLContextObj context; static GLuint framebuffer; static uint8_t pixels[SIZE * SIZE * 4]; static int failures;
static BOOL setUpGL(void)
{
	CGLPixelFormatAttribute attributes[] = { 0 };
	CGLPixelFormatObj format = NULL;
	GLint screens = 0;
	if (CGLChoosePixelFormat(attributes, &format, &screens) != kCGLNoError || format == NULL)
		return NO;
	if (CGLCreateContext(format, NULL, &context) != kCGLNoError)
		return NO;
	CGLReleasePixelFormat(format);
	CGLSetCurrentContext(context);
	GLuint renderbuffer;
	glGenFramebuffers(1, &framebuffer);
	glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
	glGenRenderbuffers(1, &renderbuffer);
	glBindRenderbuffer(GL_RENDERBUFFER, renderbuffer);
	glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, SIZE, SIZE);
	glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, renderbuffer);
	return glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE;
}

static void renderOnce(CALayer *root)
{
	glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
	glViewport(0, 0, SIZE, SIZE);
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	glOrtho(0, SIZE, 0, SIZE, -1, 1);
	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();
	glClearColor(0, 0, 0, 0);
	glClear(GL_COLOR_BUFFER_BIT);
	CARenderer *renderer = [CARenderer rendererWithCGLContext: context options: nil];
	[CATransaction flush];
	renderer.layer = root;
	renderer.bounds = CGRectMake(0, 0, SIZE, SIZE);
	[renderer beginFrameAtTime: CACurrentMediaTime() timeStamp: NULL];
	if ([renderer respondsToSelector: @selector(addUpdateRect:)])
		[renderer addUpdateRect: renderer.bounds];
	[renderer render];
	[renderer endFrame];
	renderer.layer = nil;
	glFinish();
	// Row 0 is y = 0, the bottom of the picture.
	glReadPixels(0, 0, SIZE, SIZE, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
}

static CALayer *rootLayer(void)
{
	CALayer *root = [CALayer layer];
	root.anchorPoint = CGPointZero;
	root.frame = CGRectMake(0, 0, SIZE, SIZE);
	return root;
}


// 8 x 6 cells, each another colour
static void colour(int x, int y, double c[3]) { int i = x / CELL + 8 * (y / CELL); static const uint8_t first[8][3] = {{255,255,255},{255,255,0},{0,255,255},{0,255,0},{255,0,255},{255,0,0},{0,0,255},{0,0,0}}; for (int k = 0; k < 3; k++) c[k] = i < 8 ? first[i][k] : (i * (37 + 48 * k) + 11 * k) % 256; }
typedef struct { uint32_t f; int bits, full, sx, sy; } F;
static IOSurfaceRef surface(F f, double kr, double kb, NSString *matrix) { int b = f.bits == 8 ? 1 : 2, cw = W / f.sx, ch = H / f.sy;
	NSDictionary *props = @{ (id) kIOSurfaceWidth: @W, (id) kIOSurfaceHeight: @H, (id) kIOSurfacePixelFormat: @(f.f), (id) kIOSurfacePlaneInfo: @[
		@{ (id) kIOSurfacePlaneWidth: @W, (id) kIOSurfacePlaneHeight: @H, (id) kIOSurfacePlaneBytesPerElement: @(b) },
		@{ (id) kIOSurfacePlaneWidth: @(cw), (id) kIOSurfacePlaneHeight: @(ch), (id) kIOSurfacePlaneBytesPerElement: @(2 * b) } ] };
	IOSurfaceRef s = IOSurfaceCreate((CFDictionaryRef) props); if (!s) return NULL; if (matrix) IOSurfaceSetValue(s, CFSTR("IOSurfaceYCbCrMatrix"), matrix);
	double top = (1 << f.bits) - 1, up = 1 << (f.bits - 8), y0 = f.full ? 0 : 16 * up, ys = f.full ? top : 219 * up, cs = f.full ? top : 224 * up, mid = 128 * up;
	IOSurfaceLock(s, 0, NULL); for (int p = 0; p < 2; p++) { uint8_t *base = IOSurfaceGetBaseAddressOfPlane(s, p); size_t row = IOSurfaceGetBytesPerRowOfPlane(s, p); int w = p ? cw : W, h = p ? ch : H;
		for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { double c[3]; colour(p ? x * f.sx : x, p ? y * f.sy : y, c); double r = c[0] / 255, g = c[1] / 255, bl = c[2] / 255, l = kr * r + (1 - kr - kb) * g + kb * bl;
			double v[2] = { p ? mid + cs * (bl - l) / (2 * (1 - kb)) : y0 + ys * l, mid + cs * (r - l) / (2 * (1 - kr)) };
			for (int k = 0; k <= p; k++) { int q = (int) (v[k] + 0.5); if (q > top) q = top; if (b == 1) base[y * row + x * (p + 1) + k] = q; else ((uint16_t *) (base + y * row))[x * (p + 1) + k] = q << 6; } } }
	IOSurfaceUnlock(s, 0, NULL); return s; }
int main(void) { @autoreleasepool { if (!setUpGL()) { printf("no GL\n"); return 2; }
	const F fs[] = {{'420v',8,0,2,2},{'420f',8,1,2,2},{'422v',8,0,2,1},{'422f',8,1,2,1},{'444v',8,0,1,1},{'444f',8,1,1,1},{'x420',10,0,2,2},{'xf20',10,1,2,2},{'x422',10,0,2,1},{'xf22',10,1,2,1},{'x444',10,0,1,1},{'xf44',10,1,1,1}};
	const struct { const char *name; NSString *value; double kr, kb; } ms[] = {{"601", @"ITU_R_601_4", .299, .114}, {"709", @"ITU_R_709_2", .2126, .0722}, {"2020", @"ITU_R_2020", .2627, .0593}, {"240M", @"SMPTE_240M_1995", .212, .087}, {"unmarked (601)", nil, .299, .114}};
	for (int fi = 0; fi < 12; fi++) for (int mi = 0; mi < 5; mi++) for (int flip = 0; flip < 2; flip++) { F f = fs[fi]; char n[5] = { f.f >> 24, f.f >> 16, f.f >> 8, f.f, 0 };
		IOSurfaceRef s = surface(f, ms[mi].kr, ms[mi].kb, ms[mi].value); CALayer *root = rootLayer(), *outer = [CALayer layer], *video = [CALayer layer], *after = [CALayer layer];
		outer.frame = CGRectMake(0, 0, SIZE, SIZE); outer.masksToBounds = YES; outer.geometryFlipped = flip; [root addSublayer: outer]; video.frame = CGRectMake(40, 80, W, H); video.contents = (id) s; [outer addSublayer: video];
		CGColorSpaceRef sp = CGColorSpaceCreateDeviceRGB(); CGFloat orange[4] = { 1, .5, 0, 1 }; CGColorRef o = CGColorCreate(sp, orange); after.frame = CGRectMake(0, 0, 30, 30); after.backgroundColor = o; [outer addSublayer: after];
		int worst = 0, wx = 0, wy = 0; BOOL blank = YES; for (int a = 0; a < 20 && blank; a++) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.02]]; renderOnce(root); blank = pixels[(200 * SIZE + 200) * 4 + 3] < 128; }
		for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { if (x % CELL < 3 || x % CELL > CELL - 4 || y % CELL < 3 || y % CELL > CELL - 4) continue; double c[3]; colour(x, y, c); const uint8_t *p = pixels + ((80 + H - 1 - y) * SIZE + 40 + x) * 4; for (int k = 0; k < 3; k++) { int d = abs(p[k] - (int) c[k]); if (d > worst) worst = d, wx = x, wy = y; } if (p[3] != 255) worst = 999; }
		const uint8_t *q = pixels + ((flip ? SIZE - 15 : 15) * SIZE + 15) * 4; BOOL ok = worst <= 3 && q[0] == 255 && abs(q[1] - 128) < 2 && q[2] == 0; if (!ok) failures++; if (!ok || (flip == 0 && mi < 1)) printf("%s %s %s%s: %s, furthest colour step %d of 255 (at %d,%d), next layer %d,%d,%d\n", ok ? "ok  " : "FAIL", n, ms[mi].name, flip ? " flipped" : "", blank ? "BLANK" : "drawn", worst, wx, wy, q[0], q[1], q[2]);
		CGColorRelease(o); CGColorSpaceRelease(sp); CFRelease(s); }
	GLenum e = glGetError(); printf("%d of 120 wrong; GL error %x\n", failures, e); return failures != 0; } }

// displaylayer: decoded video (one plane of luma, one of chroma) in an AVSampleBufferDisplayLayer: the first picture and the
// ones after it, from shared memory and from the app's own, and a buffer that stays the layer's while it is shown
#define GL_GLEXT_PROTOTYPES 1
#define GL_SILENCE_DEPRECATION 1
#import <Foundation/Foundation.h>
#import <QuartzCore/QuartzCore.h>
#import <AVFoundation/AVFoundation.h>
#import <CoreMedia/CoreMedia.h>
#import <CoreVideo/CoreVideo.h>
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
#define SIZE 256
#define W 160
#define H 120
static CGLContextObj context;
static GLuint framebuffer;
static uint8_t pixels[SIZE * SIZE * 4];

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

static const uint8_t *drawn(CALayer *root) // the colour in the middle of the picture
{
	[[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]];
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
	glReadPixels(0, 0, SIZE, SIZE, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
	return pixels + (SIZE / 2 * SIZE + SIZE / 2) * 4;
}

typedef struct { OSType type; int full; } Format; // the video formats CVPixelBufferCreate makes
static const uint8_t colours[4][3] = { { 220, 40, 40 }, { 30, 200, 60 }, { 40, 60, 230 }, { 128, 128, 128 } };

static void fill(CVPixelBufferRef buffer, Format f, const uint8_t colour[3], double kr, double kb)
{
	double r = colour[0] / 255., g = colour[1] / 255., b = colour[2] / 255.;
	double luma = kr * r + (1 - kr - kb) * g + kb * b, range = f.full ? 255 : 224;
	double values[3] = { f.full ? luma * 255 : 16 + luma * 219, 128 + range * (b - luma) / (2 * (1 - kb)),
	                     128 + range * (r - luma) / (2 * (1 - kr)) };
	CVPixelBufferLockBaseAddress(buffer, 0);
	for (int plane = 0; plane < 2; plane++) {
		uint8_t *base = CVPixelBufferGetBaseAddressOfPlane(buffer, plane);
		size_t row = CVPixelBufferGetBytesPerRowOfPlane(buffer, plane);
		for (size_t y = 0; y < CVPixelBufferGetHeightOfPlane(buffer, plane); y++)
			for (size_t x = 0; x < CVPixelBufferGetWidthOfPlane(buffer, plane) * (plane + 1); x++)
				base[y * row + x] = (uint8_t)(values[plane ? 1 + x % 2 : 0] + 0.5);
	}
	CVPixelBufferUnlockBaseAddress(buffer, 0);
}

static CMSampleBufferRef sample(CVPixelBufferRef buffer, int number)
{
	CMVideoFormatDescriptionRef format = NULL;
	CMSampleBufferRef made = NULL;
	CMSampleTimingInfo timing = { CMTimeMake(1, 30), CMTimeMake(number, 30), kCMTimeInvalid };
	if (CMVideoFormatDescriptionCreateForImageBuffer(NULL, buffer, &format) != noErr)
		return NULL;
	CMSampleBufferCreateReadyWithImageBuffer(NULL, buffer, format, &timing, &made);
	CFRelease(format);
	return made;
}

int main(void)
{
	@autoreleasepool {
		if (!setUpGL()) { printf("no GL\n"); return 2; }
		const Format formats[] = { { '420v', 0 }, { '420f', 1 }, { '422v', 0 }, { '422f', 1 } };
		const struct { CFStringRef name; double kr, kb; } matrices[] = {
			{ kCVImageBufferYCbCrMatrix_ITU_R_601_4, .299, .114 }, { kCVImageBufferYCbCrMatrix_ITU_R_709_2, .2126, .0722 } };
		int wrong = 0, tried = 0;
		for (int i = 0; i < 4; i++) for (int m = 0; m < 2; m++) for (int shared = 0; shared < 2; shared++) {
			Format f = formats[i];
			AVSampleBufferDisplayLayer *layer = [[AVSampleBufferDisplayLayer alloc] init];
			CALayer *root = [CALayer layer];
			root.anchorPoint = CGPointZero;
			root.frame = CGRectMake(0, 0, SIZE, SIZE);
			layer.frame = CGRectMake((SIZE - W) / 2, (SIZE - H) / 2, W, H);
			[root addSublayer: layer];
			for (int n = 0; n < 4; n++, tried++) {
				NSDictionary *attributes = shared ? @{ (id)kCVPixelBufferIOSurfacePropertiesKey: @{} } : @{};
				CVPixelBufferRef buffer = NULL;
				CVReturn created = CVPixelBufferCreate(NULL, W, H, f.type, (CFDictionaryRef)attributes, &buffer);
				if (created != kCVReturnSuccess) { printf("FAIL no buffer: %d\n", created); wrong++; continue; }
				fill(buffer, f, colours[n], matrices[m].kr, matrices[m].kb);
				CVBufferSetAttachment(buffer, kCVImageBufferYCbCrMatrixKey, matrices[m].name, kCVAttachmentMode_ShouldPropagate);
				CMSampleBufferRef frame = sample(buffer, n);
				[layer enqueueSampleBuffer: frame];
				const uint8_t *got = drawn(root);
				int far = 0;
				for (int k = 0; k < 3; k++) far = MAX(far, abs(got[k] - colours[n][k]));
				IOSurfaceRef surface = CVPixelBufferGetIOSurface(buffer);
				BOOL held = surface == NULL || IOSurfaceIsInUse(surface);
				if (far > 3 || got[3] != 255 || !held || layer.status != AVQueuedSampleBufferRenderingStatusRendering) {
					wrong++;
					printf("FAIL %c%c%c%c matrix %d %s picture %d: %d,%d,%d,%d status %d%s %s\n", f.type >> 24, f.type >> 16, f.type >> 8, f.type,
					       m, shared ? "shared" : "own memory", n, got[0], got[1], got[2], got[3], (int)layer.status, held ? "" : " not in use",
					       layer.error ? [[layer.error localizedDescription] UTF8String] : "");
				}
				CFRelease(frame);
				CVPixelBufferRelease(buffer);
			}
			[layer flushAndRemoveImage];
			const uint8_t *empty = drawn(root);
			if (empty[0] + empty[1] + empty[2] != 0) { wrong++; printf("FAIL the picture stays after flushAndRemoveImage\n"); }
			[layer removeFromSuperlayer];
			[layer release];
		}
		printf("%d of %d wrong\n", wrong, tried);
		return wrong != 0;
	}
}

// sharedview: draws with Metal into a view of a texture on a surface that every process can find, as WebGL
// does, and reads the surface from a second process. Also checks the size limit Firefox multiplies.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOSurface/IOSurface.h>
#include <mach-o/dyld.h>
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
extern size_t IOSurfaceGetPropertyMaximum(CFStringRef);
static unsigned firstPixel(IOSurfaceRef s) { IOSurfaceLock(s, kIOSurfaceLockReadOnly, NULL); unsigned p = *(unsigned *) IOSurfaceGetBaseAddress(s); IOSurfaceUnlock(s, kIOSurfaceLockReadOnly, NULL); return p; }
int main(int argc, char **argv)
{
	if (argc > 1) { IOSurfaceRef s = IOSurfaceLookup((IOSurfaceID) atoi(argv[1])); if (!s) { printf("  other process: surface not found\n"); return 2; } unsigned p = firstPixel(s), want = (unsigned) strtoul(argv[2], NULL, 16); printf("  other process: pixel %08x, want %08x\n", p, want); return p != want; }
	int bad = 0; char self[1024]; uint32_t n = sizeof(self); _NSGetExecutablePath(self, &n);
	float limit = IOSurfaceGetPropertyMaximum(kIOSurfaceWidth); int back = (int) limit; printf("widest surface %d after a trip through float: %s\n", back, back > 0 ? "ok" : "WRONG"); bad += back <= 0;
	id<MTLDevice> dev = MTLCreateSystemDefaultDevice(); if (!dev) { printf("no Metal device\n"); return 1; } id<MTLCommandQueue> q = [dev newCommandQueue];
	for (int view = 0; view < 2; view++) {
		IOSurfaceRef s = IOSurfaceCreate((CFDictionaryRef) @{ (id) kIOSurfaceWidth: @300, (id) kIOSurfaceHeight: @200, (id) kIOSurfaceBytesPerElement: @4, (id) kIOSurfacePixelFormat: @((unsigned) 'BGRA'), (id) kIOSurfaceIsGlobal: @YES });
		MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat: MTLPixelFormatBGRA8Unorm width: 300 height: 200 mipmapped: NO]; d.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead | MTLTextureUsagePixelFormatView; d.storageMode = MTLStorageModeManaged;
		id<MTLTexture> t = [dev newTextureWithDescriptor: d iosurface: s plane: 0]; if (view) t = [t newTextureViewWithPixelFormat: MTLPixelFormatBGRA8Unorm];
		MTLRenderPassDescriptor *r = [MTLRenderPassDescriptor renderPassDescriptor]; r.colorAttachments[0].texture = t; r.colorAttachments[0].loadAction = MTLLoadActionClear; r.colorAttachments[0].storeAction = MTLStoreActionStore; r.colorAttachments[0].clearColor = MTLClearColorMake(.2, .4, .6, 1);
		id<MTLCommandBuffer> b = [q commandBuffer]; [[b renderCommandEncoderWithDescriptor: r] endEncoding]; [b commit]; [b waitUntilCompleted]; usleep(200000);
		char id[16]; snprintf(id, sizeof(id), "%u", IOSurfaceGetID(s)); char *args[] = { self, id, "ff336699", NULL }; pid_t p; int st = -1; posix_spawn(&p, self, NULL, NULL, args, environ); waitpid(p, &st, 0); printf("%s: %s\n", view ? "drawn through a view" : "drawn directly", st ? "WRONG" : "ok"); bad += st != 0;
	}
	printf("%d wrong\n", bad); return bad;
}

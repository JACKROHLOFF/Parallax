// glsurf: what WebGL needs on macOS through ANGLE: a Metal texture on an IOSurface that can be rendered into, then read back through the surface
#include <objc/runtime.h>
#include <objc/message.h>
#include <IOSurface/IOSurface.h>
#include <CoreFoundation/CoreFoundation.h>
#include <stdio.h>
extern int CGLChoosePixelFormat(const int *, void **, int *);
extern id MTLCreateSystemDefaultDevice(void);
#define M(T, o, s, ...) ((T (*)(id, SEL, ##__VA_ARGS__)) objc_msgSend)
typedef struct { double r, g, b, a; } C; typedef unsigned long U;
static CFNumberRef n(int v) { return CFNumberCreate(0, kCFNumberIntType, &v); }
int main(int argc, char **argv) { if (argc > 1) { int a[] = { 0 }, c; void *f; printf("OpenGL first: %d\n", CGLChoosePixelFormat(a, &f, &c)); }
  const void *k[] = { kIOSurfaceWidth, kIOSurfaceHeight, kIOSurfaceBytesPerElement, kIOSurfacePixelFormat }, *v[] = { n(300), n(200), n(4), n('BGRA') };
  IOSurfaceRef s = IOSurfaceCreate(CFDictionaryCreate(0, k, v, 4, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks));
  id d = MTLCreateSystemDefaultDevice(); printf("device %p surface %p row %zu\n", (void *) d, (void *) s, IOSurfaceGetBytesPerRow(s)); if (!d || !s) return 1;
  for (int usage = 1; usage <= 7; usage++) for (int mode = 0; mode < 3; mode++) {
    id t = ((id (*)(id, SEL, U, U, U, BOOL)) objc_msgSend)((id) objc_getClass("MTLTextureDescriptor"), sel_getUid("texture2DDescriptorWithPixelFormat:width:height:mipmapped:"), 80, 300, 200, 0);
    ((void (*)(id, SEL, U)) objc_msgSend)(t, sel_getUid("setUsage:"), usage); ((void (*)(id, SEL, U)) objc_msgSend)(t, sel_getUid("setStorageMode:"), mode);
    id x = ((id (*)(id, SEL, id, IOSurfaceRef, U)) objc_msgSend)(d, sel_getUid("newTextureWithDescriptor:iosurface:plane:"), t, s, 0);
    printf("usage %d storage %d: %s", usage, mode, x ? "texture" : "NONE");
    if (x && (usage & 4)) { id q = ((id (*)(id, SEL)) objc_msgSend)(d, sel_getUid("newCommandQueue")), cb = ((id (*)(id, SEL)) objc_msgSend)(q, sel_getUid("commandBuffer")), p = ((id (*)(id, SEL)) objc_msgSend)((id) objc_getClass("MTLRenderPassDescriptor"), sel_getUid("renderPassDescriptor"));
      id a = ((id (*)(id, SEL, U)) objc_msgSend)(((id (*)(id, SEL)) objc_msgSend)(p, sel_getUid("colorAttachments")), sel_getUid("objectAtIndexedSubscript:"), 0); C c = { .2 * usage - .8 + .2, .4, .6, 1 };
      ((void (*)(id, SEL, id)) objc_msgSend)(a, sel_getUid("setTexture:"), x); ((void (*)(id, SEL, U)) objc_msgSend)(a, sel_getUid("setLoadAction:"), 2); ((void (*)(id, SEL, U)) objc_msgSend)(a, sel_getUid("setStoreAction:"), 1); ((void (*)(id, SEL, C)) objc_msgSend)(a, sel_getUid("setClearColor:"), c);
      id e = ((id (*)(id, SEL, id)) objc_msgSend)(cb, sel_getUid("renderCommandEncoderWithDescriptor:"), p); ((void (*)(id, SEL)) objc_msgSend)(e, sel_getUid("endEncoding")); ((void (*)(id, SEL)) objc_msgSend)(cb, sel_getUid("commit")); ((void (*)(id, SEL)) objc_msgSend)(cb, sel_getUid("waitUntilCompleted"));
      IOSurfaceLock(s, kIOSurfaceLockReadOnly, 0); unsigned px = *(unsigned *) IOSurfaceGetBaseAddress(s); IOSurfaceUnlock(s, kIOSurfaceLockReadOnly, 0); printf(", surface now %08x (want ff%02x6699)", px, (int) (c.r * 255 + .5)); }
    printf("\n"); }
  return 0; }

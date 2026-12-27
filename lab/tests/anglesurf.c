// anglesurf DIR: what Firefox's WebGL does: ANGLE from DIR, on Metal, with a picture other processes can see
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <IOSurface/IOSurface.h>
#include <CoreFoundation/CoreFoundation.h>
typedef void *P; typedef int I; static CFNumberRef n(I v) { return CFNumberCreate(0, kCFNumberIntType, &v); }
int main(int c, char **v) { char p[999]; snprintf(p, 999, "%s/libGLESv2.dylib", v[1]); P g = dlopen(p, 2); snprintf(p, 999, "%s/libEGL.dylib", v[1]); P e = dlopen(p, 2); if (!e || !g) { printf("no ANGLE: %s\n", dlerror()); return 1; }
#define F(T, name, ...) T (*name)(__VA_ARGS__) = (T (*)(__VA_ARGS__)) dlsym(e, #name)
#define G(T, name, ...) T (*name)(__VA_ARGS__) = (T (*)(__VA_ARGS__)) dlsym(g, #name)
  F(P, eglGetPlatformDisplay, unsigned, P, const long *); F(I, eglInitialize, P, I *, I *); F(I, eglGetError, void); F(const char *, eglQueryString, P, I); F(I, eglChooseConfig, P, const I *, P *, I, I *); F(I, eglGetConfigAttrib, P, P, I, I *); F(P, eglCreateContext, P, P, P, const I *); F(I, eglMakeCurrent, P, P, P, P); F(P, eglCreatePbufferFromClientBuffer, P, unsigned, P, P, const I *); F(I, eglBindTexImage, P, P, I);
  const long pa[] = { 0x3203, 0x3489, 0x3038 }; P d = eglGetPlatformDisplay(0x3202, 0, pa); I a = 0, b = 0, ok = eglInitialize(d, &a, &b); printf("display %p init %d %d.%d error %x\n", d, ok, a, b, eglGetError()); if (!ok) return 1;
  I ca[] = { 0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3021, 8, 0x3038 }; P cf[64]; I k = 0; eglChooseConfig(d, ca, cf, 64, &k); I t = 0, s = 0; eglGetConfigAttrib(d, cf[0], 0x348D, &t); eglGetConfigAttrib(d, cf[0], 0x3033, &s); printf("configs %d, texture target %x (305f 2D, 345b rectangle), surface types %x, error %x\n", k, t, s, eglGetError());
  const I xa[] = { 0x3098, 3, 0x3038 }; P x = eglCreateContext(d, cf[0], 0, xa); printf("context %p error %x, current %d\n", x, eglGetError(), eglMakeCurrent(d, 0, 0, x));
  const void *kk[] = { kIOSurfaceWidth, kIOSurfaceHeight, kIOSurfaceBytesPerElement, kIOSurfacePixelFormat }, *vv[] = { n(300), n(200), n(4), n('BGRA') }; IOSurfaceRef io = IOSurfaceCreate(CFDictionaryCreate(0, kk, vv, 4, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks));
  G(void, glGenTextures, I, unsigned *); G(void, glBindTexture, unsigned, unsigned); G(void, glGenFramebuffers, I, unsigned *); G(void, glBindFramebuffer, unsigned, unsigned); G(void, glFramebufferTexture2D, unsigned, unsigned, unsigned, unsigned, I); G(unsigned, glCheckFramebufferStatus, unsigned); G(void, glClearColor, float, float, float, float); G(void, glClear, unsigned); G(void, glFinish, void); G(unsigned, glGetError, void); G(const char *, glGetString, unsigned);
  printf("%s\n", glGetString(0x1F01)); const I f[] = { 0x80E1, 0x1908 };
  for (I q = 0; q < 4; q++) { unsigned gt = q & 1 ? 0x84F5 : 0x0DE1; const I sa[] = { 0x3057, 300, 0x3056, 200, 0x345A, 0, 0x3081, q & 1 ? 0x345B : 0x305F, 0x345D, f[q >> 1], 0x3080, 0x305E, 0x345C, 0x1401, 0x3038 };
    P su = eglCreatePbufferFromClientBuffer(d, 0x3454, io, cf[0], sa); I er = eglGetError(); printf("%s, %s: surface %p error %x", q & 1 ? "rectangle" : "2D", q >> 1 ? "RGBA" : "BGRA", su, er); if (!su) { printf("\n"); continue; }
    unsigned tx, fb; glGenTextures(1, &tx); glBindTexture(gt, tx); I bd = eglBindTexImage(d, su, 0x3084); er = eglGetError(); glGenFramebuffers(1, &fb); glBindFramebuffer(0x8D40, fb); glFramebufferTexture2D(0x8D40, 0x8CE0, gt, tx, 0); unsigned st = glCheckFramebufferStatus(0x8D40); glClearColor(.2f, .4f, .6f, 1); glClear(0x4000); glFinish();
    IOSurfaceLock(io, 1, 0); unsigned px = *(unsigned *) IOSurfaceGetBaseAddress(io); IOSurfaceUnlock(io, 1, 0); printf(", bind %d error %x, framebuffer %x (want 8cd5), pixel %08x (want ff336699), gl %x\n", bd, er, st, px, glGetError()); }
  return 0; }

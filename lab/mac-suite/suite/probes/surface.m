// surface.m: size limits, and one process's pictures as another process sees them.
#import <CoreFoundation/CoreFoundation.h>
#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>
static IOSurfaceRef make(int global) {
  return IOSurfaceCreate((CFDictionaryRef)@{(id)kIOSurfaceWidth: @64, (id)kIOSurfaceHeight: @64, (id)kIOSurfaceBytesPerElement: @4,
    (id)kIOSurfacePixelFormat: @((uint32_t)'BGRA'), @"IOSurfaceIsGlobal": global ? @YES : @NO});
}
static void fill(IOSurfaceRef s, unsigned v) {
  IOSurfaceLock(s, 0, NULL); unsigned char *p = IOSurfaceGetBaseAddress(s); size_t row = IOSurfaceGetBytesPerRow(s);
  for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) ((unsigned *)(p + y * row))[x] = v; IOSurfaceUnlock(s, 0, NULL);
}
static unsigned peek(IOSurfaceRef s) { IOSurfaceLock(s, kIOSurfaceLockReadOnly, NULL); unsigned v = *(unsigned *)((char *)IOSurfaceGetBaseAddress(s) + 33 * IOSurfaceGetBytesPerRow(s) + 33 * 4); IOSurfaceUnlock(s, kIOSurfaceLockReadOnly, NULL); return v; }
int main(int argc, char **argv) {
  @autoreleasepool {
    if (argc > 1) { // an unrelated reader: look the number up, twice, with a pause for the writer in between
      IOSurfaceRef s = IOSurfaceLookup((IOSurfaceID)atoi(argv[1])); if (!s) { printf("none\n"); return 0; }
      unsigned a = peek(s), g = IOSurfaceGetSeed(s); printf("%08x\n", a); fflush(stdout); getchar(); printf("%08x %d\n", peek(s), IOSurfaceGetSeed(s) != g); return 0; }
    CFStringRef keys[] = {kIOSurfaceWidth, kIOSurfaceHeight, kIOSurfaceBytesPerRow, kIOSurfacePlaneWidth, kIOSurfacePlaneHeight}; const char *names[] = {"width", "height", "bytes per row", "plane width", "plane height"};
    printf("{\"limits\":{"); for (int i = 0; i < 5; i++) { size_t m = IOSurfaceGetPropertyMaximum(keys[i]); volatile float f = (float)m; volatile int n = (int)f;
      printf("%s\"%s\":{\"raw\":%zu,\"int\":%d,\"through a float\":%d}", i ? "," : "", names[i], m, (int)m, n); } printf("}"); fflush(stdout);
    for (int global = 1; global >= 0; global--) {
      IOSurfaceRef s = make(global); fill(s, 0xff112233); char cmd[600], a[64] = "", b[64] = ""; int in[2], out[2]; pipe(in); pipe(out);
      pid_t c = fork(); if (!c) { dup2(in[0], 0); dup2(out[1], 1); close(in[1]); close(out[0]); snprintf(cmd, sizeof cmd, "%u", IOSurfaceGetID(s)); execl(argv[0], argv[0], cmd, NULL); _exit(9); }
      close(in[0]); close(out[1]); FILE *r = fdopen(out[0], "r"); fgets(a, sizeof a, r); fill(s, 0xff445566); write(in[1], "\n", 1); fgets(b, sizeof b, r); int st; waitpid(c, &st, 0);
      a[strcspn(a, "\n")] = 0; b[strcspn(b, "\n")] = 0; printf(",\"%s\":{\"first look\":\"%s\",\"after the writer changed it\":\"%s\"}", global ? "public" : "private", a, b); fflush(stdout); }
    printf("}\n");
  }
  return 0;
}

// media-planar-buffer.c: a picture that lies in memory in two planes (NV12, as decoders and cameras give it) is wrapped without a copy, and let go with the callback. CVPixelBuffer.h.
//   clang -o t media-planar-buffer.c -framework CoreVideo -framework CoreFoundation && ./t
#include "check.h"
#include <CoreVideo/CoreVideo.h>
#include <string.h>
static int released; static void letGo(void *info, const void *data, size_t size, size_t planes, const void *address[]) { released++; }
int main(void) {
  enum { W = 64, H = 32, ROW = 80 }; static unsigned char bytes[ROW * H + ROW * H / 2]; for (size_t i = 0; i < sizeof bytes; i++) bytes[i] = (unsigned char)(i * 7);
  void *base[2] = {bytes, bytes + ROW * H}; size_t w[2] = {W, W / 2}, h[2] = {H, H / 2}, row[2] = {ROW, ROW}; CVPixelBufferRef b = NULL;
  CVReturn r = CVPixelBufferCreateWithPlanarBytes(NULL, W, H, kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange, NULL, 0, 2, base, w, h, row, letGo, NULL, NULL, &b);
  expect(r == kCVReturnSuccess && b, "two planes are wrapped", "error %d", (int)r); if (!b) return finish();
  CVPixelBufferLockBaseAddress(b, kCVPixelBufferLock_ReadOnly);
  expect(CVPixelBufferGetPlaneCount(b) == 2, "it has two planes", "got %zu", CVPixelBufferGetPlaneCount(b)); expect(CVPixelBufferGetBaseAddressOfPlane(b, 1) == base[1], "the same bytes, no copy", "another address");
  expect(CVPixelBufferGetWidthOfPlane(b, 1) == W / 2 && CVPixelBufferGetHeightOfPlane(b, 1) == H / 2 && CVPixelBufferGetBytesPerRowOfPlane(b, 1) == ROW, "with their size", "%zux%zu, %zu a row", CVPixelBufferGetWidthOfPlane(b, 1), CVPixelBufferGetHeightOfPlane(b, 1), CVPixelBufferGetBytesPerRowOfPlane(b, 1));
  CVPixelBufferUnlockBaseAddress(b, kCVPixelBufferLock_ReadOnly); CVPixelBufferRelease(b); expect(released == 1, "let go once", "got %d", released);
  return finish();
}

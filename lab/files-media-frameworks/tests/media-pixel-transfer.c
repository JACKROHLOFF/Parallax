// media-pixel-transfer.c: VTPixelTransferSession copies a picture into another size and pixel format (VideoToolbox/VTPixelTransferSession.h: "copies and/or converts pixel buffers").
// clang -framework VideoToolbox -framework CoreVideo -framework CoreFoundation media-pixel-transfer.c
#include <VideoToolbox/VideoToolbox.h>
#include <VideoToolbox/VTPixelTransferSession.h>
#include "check.h"
static CVPixelBufferRef buffer(size_t w, size_t h, OSType format) { CVPixelBufferRef b = NULL; CVPixelBufferCreate(NULL, w, h, format, NULL, &b); return b; }
int main(void) {
  CVPixelBufferRef from = buffer(64, 64, kCVPixelFormatType_32BGRA), small = buffer(32, 32, kCVPixelFormatType_32BGRA), video = buffer(64, 64, kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange);
  if (!from || !small || !video) { expect(0, "buffers", "no pixel buffer, expected three"); return finish(); }
  CVPixelBufferLockBaseAddress(from, 0);
  for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) { unsigned char *p = (unsigned char *) CVPixelBufferGetBaseAddress(from) + y * CVPixelBufferGetBytesPerRow(from) + 4 * x; p[0] = 0; p[1] = 0; p[2] = 255; p[3] = 255; } // red
  CVPixelBufferUnlockBaseAddress(from, 0);
  VTPixelTransferSessionRef session = NULL; OSStatus e = VTPixelTransferSessionCreate(NULL, &session);
  expect(!e && session, "a session is made", "status %d, session %p, expected 0 and one", (int) e, (void *) session);
  if (session) {
    e = VTPixelTransferSessionTransferImage(session, from, small); expect(!e, "half the size", "status %d, expected 0", (int) e);
    CVPixelBufferLockBaseAddress(small, kCVPixelBufferLock_ReadOnly); unsigned char *p = (unsigned char *) CVPixelBufferGetBaseAddress(small) + 16 * CVPixelBufferGetBytesPerRow(small) + 4 * 16;
    expect(p[2] > 240 && p[1] < 16 && p[0] < 16, "still red", "b %d g %d r %d, expected about 0 0 255", p[0], p[1], p[2]); CVPixelBufferUnlockBaseAddress(small, kCVPixelBufferLock_ReadOnly);
    e = VTPixelTransferSessionTransferImage(session, from, video); expect(!e, "into a video format", "status %d, expected 0", (int) e);
    CVPixelBufferLockBaseAddress(video, kCVPixelBufferLock_ReadOnly); p = (unsigned char *) CVPixelBufferGetBaseAddressOfPlane(video, 0) + 32 * CVPixelBufferGetBytesPerRowOfPlane(video, 0) + 32;
    expect(*p > 45 && *p < 95, "red's brightness", "Y %d, expected 63 (BT.709) to 81 (BT.601)", *p); CVPixelBufferUnlockBaseAddress(video, kCVPixelBufferLock_ReadOnly);
    VTPixelTransferSessionInvalidate(session); CFRelease(session);
  }
  return finish();
}

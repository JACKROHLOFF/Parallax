// metal.m: clear a texture, then draw a triangle over half of it with shaders compiled here, and read both back.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <stdio.h>
#define SAY(...) do { printf(__VA_ARGS__); printf("\n"); fflush(stdout); } while (0)
static void read4(id<MTLCommandQueue> q, id<MTLTexture> t, id<MTLDevice> d, const char *what) {
  id<MTLBuffer> b = [d newBufferWithLength: 64 * 256 options: MTLResourceStorageModeShared]; id<MTLCommandBuffer> c = [q commandBuffer]; id<MTLBlitCommandEncoder> e = [c blitCommandEncoder];
  [e copyFromTexture: t sourceSlice: 0 sourceLevel: 0 sourceOrigin: MTLOriginMake(0, 0, 0) sourceSize: MTLSizeMake(64, 64, 1) toBuffer: b destinationOffset: 0 destinationBytesPerRow: 256 destinationBytesPerImage: 64 * 256];
  [e endEncoding]; [c commit]; [c waitUntilCompleted]; unsigned char *p = [b contents];
  SAY("%s left %d,%d,%d right %d,%d,%d status %d", what, p[32 * 256 + 8 * 4], p[32 * 256 + 8 * 4 + 1], p[32 * 256 + 8 * 4 + 2], p[32 * 256 + 56 * 4], p[32 * 256 + 56 * 4 + 1], p[32 * 256 + 56 * 4 + 2], (int)c.status);
}
int main(void) {
  @autoreleasepool {
    id<MTLDevice> d = MTLCreateSystemDefaultDevice(); if (!d) { SAY("device none"); return 1; }
    SAY("device %s", d.name.UTF8String);
    MTLTextureDescriptor *td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat: MTLPixelFormatRGBA8Unorm width: 64 height: 64 mipmapped: NO];
    td.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead; td.storageMode = MTLStorageModePrivate; id<MTLTexture> t = [d newTextureWithDescriptor: td]; id<MTLCommandQueue> q = [d newCommandQueue];
    MTLRenderPassDescriptor *rp = [MTLRenderPassDescriptor renderPassDescriptor]; rp.colorAttachments[0].texture = t; rp.colorAttachments[0].loadAction = MTLLoadActionClear; rp.colorAttachments[0].storeAction = MTLStoreActionStore; rp.colorAttachments[0].clearColor = MTLClearColorMake(1, 0, 0, 1);
    id<MTLCommandBuffer> c = [q commandBuffer]; [[c renderCommandEncoderWithDescriptor: rp] endEncoding]; [c commit]; [c waitUntilCompleted]; read4(q, t, d, "clear");
    NSError *err = nil; id<MTLLibrary> l = [d newLibraryWithSource: @"#include <metal_stdlib>\nusing namespace metal; vertex float4 v(uint i [[vertex_id]]) { float2 p[4] = {{0,-1},{1,-1},{0,1},{1,1}}; return float4(p[i], 0, 1); } fragment float4 f() { return float4(0, 1, 0, 1); }" options: nil error: &err];
    if (!l) { SAY("shaders failed: %s", err.localizedDescription.UTF8String); return 2; } SAY("shaders compiled");
    MTLRenderPipelineDescriptor *pd = [MTLRenderPipelineDescriptor new]; pd.vertexFunction = [l newFunctionWithName: @"v"]; pd.fragmentFunction = [l newFunctionWithName: @"f"]; pd.colorAttachments[0].pixelFormat = MTLPixelFormatRGBA8Unorm;
    id<MTLRenderPipelineState> ps = [d newRenderPipelineStateWithDescriptor: pd error: &err]; if (!ps) { SAY("pipeline failed: %s", err.localizedDescription.UTF8String); return 3; }
    c = [q commandBuffer]; id<MTLRenderCommandEncoder> e = [c renderCommandEncoderWithDescriptor: rp]; [e setRenderPipelineState: ps]; [e drawPrimitives: MTLPrimitiveTypeTriangleStrip vertexStart: 0 vertexCount: 4]; [e endEncoding]; [c commit]; [c waitUntilCompleted]; read4(q, t, d, "draw");
  }
  return 0;
}

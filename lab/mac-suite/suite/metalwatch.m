// metalwatch.m: loaded into a Mac program (WATCH=metalwatch with look.sh), it writes down what the program asks of Metal, as lines that begin with METAL: each picture that it
// takes from a layer, each render pass with its target and clear colour, the draw calls in it, what the command buffer says when it is done, and how much of the finished
// picture has a colour of its own. The first METAL_LINES (default 60) lines. METAL_PICTURES=1: the first eight finished pictures as /tmp/views-metal-N.png (what a layer shows can't be read, so another texture takes its place and the window stays empty).
// So "draws nothing", "draws, but nothing is to be seen in it" and "drawn, but not shown" can be told apart.
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#include <stdatomic.h>
#include <stdlib.h>

static atomic_int lines;
#define SAY(...) do { if (atomic_fetch_add(&lines, 1) < (getenv("METAL_LINES") ? atoi(getenv("METAL_LINES")) : 60)) fprintf(stderr, "METAL " __VA_ARGS__); } while (0)

// Puts a function in place of a method, once for each class that has the method itself. The method from before is kept under the class.
static IMP before(id object, SEL selector) {
    char key[256];
    for (Class c = object_getClass(object); c; c = class_getSuperclass(c)) {
        snprintf(key, sizeof(key), "metalwatch %s", sel_getName(selector));
        NSValue *kept = objc_getAssociatedObject(c, sel_registerName(key));
        if (kept) return (IMP) [kept pointerValue];
    }
    return NULL;
}

static void watch(id object, SEL selector, IMP with) {
    char key[256];
    Class c = object_getClass(object);
    Method m = class_getInstanceMethod(c, selector);
    if (!m) return;
    while (class_getSuperclass(c) && class_getInstanceMethod(class_getSuperclass(c), selector) == m) c = class_getSuperclass(c);
    snprintf(key, sizeof(key), "metalwatch %s", sel_getName(selector));
    @synchronized([NSObject class]) {
        if (method_getImplementation(m) == with) return;
        objc_setAssociatedObject(c, sel_registerName(key), [NSValue valueWithPointer: (void *) method_getImplementation(m)], OBJC_ASSOCIATION_RETAIN);
        method_setImplementation(m, with);
    }
}

static void drawn(id self, SEL s, MTLPrimitiveType type, NSUInteger start, NSUInteger count) {
    SAY("  draw %lu vertices from %lu\n", (unsigned long) count, (unsigned long) start);
    ((void (*)(id, SEL, MTLPrimitiveType, NSUInteger, NSUInteger)) before(self, s))(self, s, type, start, count);
}
static void drawnInstances(id self, SEL s, MTLPrimitiveType type, NSUInteger start, NSUInteger count, NSUInteger instances) {
    SAY("  draw %lu vertices, %lu times\n", (unsigned long) count, (unsigned long) instances);
    ((void (*)(id, SEL, MTLPrimitiveType, NSUInteger, NSUInteger, NSUInteger)) before(self, s))(self, s, type, start, count, instances);
}
static void drawnInstancesFrom(id self, SEL s, MTLPrimitiveType type, NSUInteger start, NSUInteger count, NSUInteger instances, NSUInteger base) {
    SAY("  draw %lu vertices, %lu times from %lu\n", (unsigned long) count, (unsigned long) instances, (unsigned long) base);
    ((void (*)(id, SEL, MTLPrimitiveType, NSUInteger, NSUInteger, NSUInteger, NSUInteger)) before(self, s))(self, s, type, start, count, instances, base);
}
static void drawnIndexed(id self, SEL s, MTLPrimitiveType type, NSUInteger count, MTLIndexType indices, id buffer, NSUInteger offset) {
    SAY("  draw %lu indices\n", (unsigned long) count);
    ((void (*)(id, SEL, MTLPrimitiveType, NSUInteger, MTLIndexType, id, NSUInteger)) before(self, s))(self, s, type, count, indices, buffer, offset);
}
static void drawnIndexedInstances(id self, SEL s, MTLPrimitiveType type, NSUInteger count, MTLIndexType indices, id buffer, NSUInteger offset, NSUInteger instances) {
    SAY("  draw %lu indices, %lu times\n", (unsigned long) count, (unsigned long) instances);
    ((void (*)(id, SEL, MTLPrimitiveType, NSUInteger, MTLIndexType, id, NSUInteger, NSUInteger)) before(self, s))(self, s, type, count, indices, buffer, offset, instances);
}

static void finished(id<MTLTexture> texture, unsigned long pass) {
    static atomic_int pictures;
    if ([texture pixelFormat] != MTLPixelFormatBGRA8Unorm && [texture pixelFormat] != MTLPixelFormatBGRA8Unorm_sRGB) return;
    NSUInteger w = [texture width], h = [texture height];
    uint32_t *pixels = malloc(w * h * 4);
    @try { [texture getBytes: pixels bytesPerRow: w * 4 fromRegion: MTLRegionMake2D(0, 0, w, h) mipmapLevel: 0]; } @catch (id e) { SAY("pass %lu ended; its picture can't be read: %s\n", pass, [[e description] UTF8String]); free(pixels); return; }
    size_t other = 0;
    for (size_t i = 0; i < w * h; i++) other += pixels[i] != pixels[0];
    int n = atomic_fetch_add(&pictures, 1);
    SAY("pass %lu shows %lu x %lu: first pixel %08x, %.1f%% differ from it\n", pass, (unsigned long) w, (unsigned long) h, pixels[0], 100. * other / (w * h));
    if (n < 8 && getenv("METAL_PICTURES")) @autoreleasepool {
        CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
        CGContextRef context = CGBitmapContextCreate(pixels, w, h, 8, w * 4, space, kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
        CGImageRef image = CGBitmapContextCreateImage(context);
        NSBitmapImageRep *rep = [[[NSBitmapImageRep alloc] initWithCGImage: image] autorelease];
        [[rep representationUsingType: NSPNGFileType properties: @{}] writeToFile: [NSString stringWithFormat: @"/tmp/views-metal-%d.png", n + 1] atomically: NO];
        CGImageRelease(image); CGContextRelease(context); CGColorSpaceRelease(space);
    }
    free(pixels);
}

static id encoder(id self, SEL s, MTLRenderPassDescriptor *d) {
    static atomic_ulong passes;
    unsigned long pass = atomic_fetch_add(&passes, 1) + 1;
    MTLRenderPassColorAttachmentDescriptor *a = [d colorAttachments][0];
    id<MTLTexture> t = [a texture];
    SAY("pass %lu into %lu x %lu, format %lu, load %lu, store %lu, cleared to %g %g %g %g\n", pass, (unsigned long) [t width], (unsigned long) [t height], (unsigned long) [t pixelFormat],
        (unsigned long) [a loadAction], (unsigned long) [a storeAction], [a clearColor].red, [a clearColor].green, [a clearColor].blue, [a clearColor].alpha);
    if (getenv("METAL_PICTURES") && t) {
        // The picture of a layer can't be read: one of the same kind takes its place, and the window stays without it.
        MTLTextureDescriptor *like = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat: [t pixelFormat] width: [t width] height: [t height] mipmapped: NO];
        [like setUsage: MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead];
        id<MTLTexture> mine = [t sampleCount] == 1 ? [[[(id<MTLCommandBuffer>) self device] newTextureWithDescriptor: like] autorelease] : nil;
        if (mine) { t = mine; [a setTexture: mine]; }
    }
    id e = ((id (*)(id, SEL, id)) before(self, s))(self, s, d);
    if (!e) { SAY("pass %lu: no encoder\n", pass); return e; }
    watch(e, @selector(drawPrimitives:vertexStart:vertexCount:), (IMP) drawn);
    watch(e, @selector(drawPrimitives:vertexStart:vertexCount:instanceCount:), (IMP) drawnInstances);
    watch(e, @selector(drawPrimitives:vertexStart:vertexCount:instanceCount:baseInstance:), (IMP) drawnInstancesFrom);
    watch(e, @selector(drawIndexedPrimitives:indexCount:indexType:indexBuffer:indexBufferOffset:), (IMP) drawnIndexed);
    watch(e, @selector(drawIndexedPrimitives:indexCount:indexType:indexBuffer:indexBufferOffset:instanceCount:), (IMP) drawnIndexedInstances);
    [(id<MTLCommandBuffer>) self addScheduledHandler: ^(id<MTLCommandBuffer> b) { SAY("pass %lu is on its way\n", pass); }];
    [(id<MTLCommandBuffer>) self addCompletedHandler: ^(id<MTLCommandBuffer> b) {
        if ([b error]) SAY("pass %lu ended with %s\n", pass, [[[b error] description] UTF8String]);
        else finished(t, pass);
    }];
    return e;
}

static id buffer(id self, SEL s) {
    id b = ((id (*)(id, SEL)) before(self, s))(self, s);
    if (b) watch(b, @selector(renderCommandEncoderWithDescriptor:), (IMP) encoder);
    else SAY("no command buffer\n");
    return b;
}

static id queue(id self, SEL s) {
    id q = ((id (*)(id, SEL)) before(self, s))(self, s);
    SAY("queue %s\n", q ? "made" : "refused");
    if (q) { watch(q, @selector(commandBuffer), (IMP) buffer); watch(q, @selector(commandBufferWithUnretainedReferences), (IMP) buffer); }
    return q;
}

static id queueOf(id self, SEL s, NSUInteger count) {
    id q = ((id (*)(id, SEL, NSUInteger)) before(self, s))(self, s, count);
    SAY("queue of %lu %s\n", (unsigned long) count, q ? "made" : "refused");
    if (q) { watch(q, @selector(commandBuffer), (IMP) buffer); watch(q, @selector(commandBufferWithUnretainedReferences), (IMP) buffer); }
    return q;
}

static id library(id self, SEL s, id data, NSError **error) {
    id l = ((id (*)(id, SEL, id, NSError **)) before(self, s))(self, s, data, error);
    SAY("library of %lu bytes: %s\n", (unsigned long) [(NSData *) data length], l ? [[[l functionNames] componentsJoinedByString: @" "] UTF8String] : error ? [[*error description] UTF8String] : "refused");
    return l;
}

static id pipeline(id self, SEL s, MTLRenderPipelineDescriptor *d, NSError **error) {
    id p = ((id (*)(id, SEL, id, NSError **)) before(self, s))(self, s, d, error);
    SAY("pipeline %s + %s: %s\n", [[[d vertexFunction] name] UTF8String], [[[d fragmentFunction] name] UTF8String], p ? "made" : error ? [[*error description] UTF8String] : "refused");
    return p;
}

static id drawable(id self, SEL s) {
    id d = ((id (*)(id, SEL)) before(self, s))(self, s);
    CGSize size = [(CAMetalLayer *) self drawableSize];
    SAY("drawable of a layer %g x %g, size %g x %g: %s\n", [(CALayer *) self bounds].size.width, [(CALayer *) self bounds].size.height, size.width, size.height, d ? "given" : "NONE");
    return d;
}

__attribute__((constructor)) static void begin(void) {
    @autoreleasepool {
        CAMetalLayer *layer = [CAMetalLayer layer];
        watch(layer, @selector(nextDrawable), (IMP) drawable);
        id device = [MTLCreateSystemDefaultDevice() autorelease];
        if (!device) { SAY("no device\n"); return; }
        SAY("device %s\n", [[device name] UTF8String]);
        watch(device, @selector(newCommandQueue), (IMP) queue);
        watch(device, @selector(newCommandQueueWithMaxCommandBufferCount:), (IMP) queueOf);
        watch(device, @selector(newLibraryWithData:error:), (IMP) library);
        watch(device, @selector(newRenderPipelineStateWithDescriptor:error:), (IMP) pipeline);
    }
}

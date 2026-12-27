// mslwatch.m: loaded into an app (DYLD_INSERT_LIBRARIES), it writes down each Metal shader Darling refuses to compile and each pipeline
// it refuses to make: /tmp/mslwatch-PID-N.metal with the reason in its first lines. A diagnosis.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/runtime.h>
#include <stdatomic.h>
#include <unistd.h>
static atomic_int number;
static IMP sourceWas, renderWas, computeWas, computeOptWas;
static void note(NSString *kind, NSError *error, NSString *text) {
    NSString *path = [NSString stringWithFormat:@"/tmp/mslwatch-%d-%d.metal", getpid(), atomic_fetch_add(&number, 1)];
    NSString *why = [[error localizedDescription] stringByReplacingOccurrencesOfString:@"\n" withString:@"\n// "];
    [[NSString stringWithFormat:@"// %@: %@\n%@\n", kind, why, text] writeToFile:path atomically:NO encoding:NSUTF8StringEncoding error:NULL];
    fprintf(stderr, "MSLWATCH %s: %s\n", [kind UTF8String], [[why substringToIndex:MIN([why length], 400)] UTF8String]);
}
static id source(id self, SEL _cmd, NSString *text, MTLCompileOptions *options, NSError **error) {
    NSError *mine = nil; id made = ((id (*)(id, SEL, id, id, NSError **))sourceWas)(self, _cmd, text, options, &mine);
    if (!made) note(@"library", mine, text);
    if (error) *error = mine;
    return made;
}
static id render(id self, SEL _cmd, MTLRenderPipelineDescriptor *d, NSUInteger options, id *reflection, NSError **error) {
    NSError *mine = nil; id made = ((id (*)(id, SEL, id, NSUInteger, id *, NSError **))renderWas)(self, _cmd, d, options, reflection, &mine);
    if (!made) note(@"render pipeline", mine, [d description]);
    if (error) *error = mine;
    return made;
}
static id compute(id self, SEL _cmd, id<MTLFunction> f, NSError **error) {
    NSError *mine = nil; id made = ((id (*)(id, SEL, id, NSError **))computeWas)(self, _cmd, f, &mine);
    if (!made) note(@"compute pipeline", mine, [f name]);
    if (error) *error = mine;
    return made;
}
__attribute__((constructor)) static void start(void) {
    Class c = objc_getClass("MTLDeviceInternal"); if (!c) return;
    Method m = class_getInstanceMethod(c, @selector(newLibraryWithSource:options:error:)); if (m) sourceWas = method_setImplementation(m, (IMP)source);
    m = class_getInstanceMethod(c, @selector(newRenderPipelineStateWithDescriptor:options:reflection:error:)); if (m) renderWas = method_setImplementation(m, (IMP)render);
    m = class_getInstanceMethod(c, @selector(newComputePipelineStateWithFunction:error:)); if (m) computeWas = method_setImplementation(m, (IMP)compute);
}

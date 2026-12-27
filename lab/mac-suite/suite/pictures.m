// pictures.m: loaded into a Mac program (look.sh with WATCH=pictures), it writes to the program's log each call that makes, sizes or draws an NSImage,
// with its arguments and result: how a program makes its thumbnails and icons, when one of them comes out wrong.
#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <stdio.h>

#define SAY(...) fprintf(stderr, "pictures: %s\n", [[NSString stringWithFormat: __VA_ARGS__] UTF8String])
#define R(r) NSStringFromRect(r)

static NSString *what(id image) {
    if (![image isKindOfClass: [NSImage class]]) return [image isKindOfClass: [NSImageRep class]] ? [NSString stringWithFormat: @"%@ %p %@ (%ld x %ld)", [image class], image, NSStringFromSize([image size]), (long) [image pixelsWide], (long) [image pixelsHigh]] : [image description];
    NSMutableString *s = [NSMutableString stringWithFormat: @"%p %@", image, NSStringFromSize([image size])];
    for (NSImageRep *r in [image representations]) [s appendFormat: @" [%@]", what(r)];
    return s;
}

// The old implementation is in `old`, the class method's class is found through object_getClass.
#define TAKE(CLASS, SELECTOR, TYPE, RETURN, PARAMETERS, ...) do { \
    SEL sel = @selector(SELECTOR); Method m = class_getInstanceMethod(CLASS, sel); \
    if (m) { typedef RETURN (*F) TYPE; __block F old = (F) method_getImplementation(m); method_setImplementation(m, imp_implementationWithBlock(^RETURN PARAMETERS { __VA_ARGS__ })); } \
    else fprintf(stderr, "pictures: no " #SELECTOR "\n"); } while (0)

__attribute__((constructor)) static void begin(void) {
    Class I = [NSImage class], M = object_getClass(I), P = [NSImageRep class], B = [NSBitmapImageRep class];
    TAKE(I, setSize:, (id, SEL, NSSize), void, (id me, NSSize s), SAY(@"%@ setSize: %@", what(me), NSStringFromSize(s)); old(me, sel, s););
    TAKE(I, lockFocus, (id, SEL), void, (id me), SAY(@"%@ lockFocus", what(me)); old(me, sel););
    TAKE(I, initWithCGImage:size:, (id, SEL, CGImageRef, NSSize), id, (id me, CGImageRef c, NSSize s), id r = old(me, sel, c, s); SAY(@"initWithCGImage: (%zu x %zu) size: %@ = %@", CGImageGetWidth(c), CGImageGetHeight(c), NSStringFromSize(s), what(r)); return r;);
    TAKE(I, initWithContentsOfURL:, (id, SEL, NSURL *), id, (id me, NSURL *u), id r = old(me, sel, u); SAY(@"initWithContentsOfURL: %@ = %@", u, what(r)); return r;);
    TAKE(I, initWithContentsOfFile:, (id, SEL, NSString *), id, (id me, NSString *u), id r = old(me, sel, u); SAY(@"initWithContentsOfFile: %@ = %@", u, what(r)); return r;);
    TAKE(I, initWithData:, (id, SEL, NSData *), id, (id me, NSData *u), id r = old(me, sel, u); SAY(@"initWithData: %lu bytes = %@", (unsigned long) [u length], what(r)); return r;);
    TAKE(I, bestRepresentationForRect:context:hints:, (id, SEL, NSRect, id, id), id, (id me, NSRect q, id c, id h), id r = old(me, sel, q, c, h); SAY(@"%@ bestRepresentationForRect: %@ = %@", what(me), R(q), what(r)); return r;);
    TAKE(I, drawInRect:fromRect:operation:fraction:respectFlipped:hints:, (id, SEL, NSRect, NSRect, NSUInteger, CGFloat, BOOL, id), void, (id me, NSRect q, NSRect f, NSUInteger o, CGFloat a, BOOL y, id h), SAY(@"%@ drawInRect: %@ fromRect: %@ operation: %lu respectFlipped: %d hints: %@", what(me), R(q), R(f), (unsigned long) o, y, h); old(me, sel, q, f, o, a, y, h););
    TAKE(I, drawInRect:fromRect:operation:fraction:, (id, SEL, NSRect, NSRect, NSUInteger, CGFloat), void, (id me, NSRect q, NSRect f, NSUInteger o, CGFloat a), SAY(@"%@ drawInRect: %@ fromRect: %@ operation: %lu", what(me), R(q), R(f), (unsigned long) o); old(me, sel, q, f, o, a););
    TAKE(I, TIFFRepresentation, (id, SEL), id, (id me), id r = old(me, sel); SAY(@"%@ TIFFRepresentation = %@", what(me), what([NSBitmapImageRep imageRepWithData: r])); return r;);
    TAKE(I, CGImageForProposedRect:context:hints:, (id, SEL, NSRect *, id, id), CGImageRef, (id me, NSRect *q, id c, id h), CGImageRef r = old(me, sel, q, c, h); SAY(@"%@ CGImageForProposedRect: %@ = %zu x %zu", what(me), q ? R(*q) : @"NULL", r ? CGImageGetWidth(r) : 0, r ? CGImageGetHeight(r) : 0); return r;);
    TAKE(M, imageWithSize:flipped:drawingHandler:, (id, SEL, NSSize, BOOL, id), id, (id me, NSSize s, BOOL y, id b), id r = old(me, sel, s, y, b); SAY(@"imageWithSize: %@ flipped: %d = %@", NSStringFromSize(s), y, what(r)); return r;);
    TAKE(P, drawInRect:, (id, SEL, NSRect), BOOL, (id me, NSRect q), SAY(@"%@ drawInRect: %@", what(me), R(q)); return old(me, sel, q););
    TAKE(B, representationUsingType:properties:, (id, SEL, NSUInteger, id), id, (id me, NSUInteger t, id p), id r = old(me, sel, t, p); SAY(@"%@ representationUsingType: %lu = %lu bytes", what(me), (unsigned long) t, (unsigned long) [r length]); return r;);
}

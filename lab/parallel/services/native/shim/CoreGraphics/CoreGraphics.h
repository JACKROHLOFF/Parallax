/* Colors only; standin/Graphics.m has them */
#ifndef SVC_NATIVE_COREGRAPHICS_H_
#define SVC_NATIVE_COREGRAPHICS_H_
#include <stddef.h>
typedef struct CGColor *CGColorRef;
typedef struct CGContext *CGContextRef;
typedef struct CGImage *CGImageRef;
typedef struct CGColorSpace *CGColorSpaceRef;
typedef struct CGPath *CGPathRef;
typedef struct CGGradient *CGGradientRef;
typedef struct CGFont *CGFontRef;
typedef struct CGLayer *CGLayerRef;
typedef struct CGDataProvider *CGDataProviderRef;
typedef struct CGDataConsumer *CGDataConsumerRef;
typedef struct CGPDFDocument *CGPDFDocumentRef;
typedef struct CGPDFPage *CGPDFPageRef;
typedef struct CGPattern *CGPatternRef;
typedef struct CGShading *CGShadingRef;
typedef struct CGFunction *CGFunctionRef;
typedef struct CGImageSource *CGImageSourceRef;
typedef struct CGImageDestination *CGImageDestinationRef;
typedef struct CGEvent *CGEventRef;
typedef struct CGEventSource *CGEventSourceRef;
typedef struct CGPath *CGMutablePathRef;
typedef unsigned CGDirectDisplayID, CGWindowID, CGBitmapInfo, CGError;
typedef unsigned short CGKeyCode, CGGlyph;
#ifndef CG_EXTERN
#define CG_EXTERN extern
#endif
CGColorRef CGColorCreateGenericRGB(double r, double g, double b, double a);
CGColorRef CGColorRetain(CGColorRef color);
void CGColorRelease(CGColorRef color);
size_t CGColorGetNumberOfComponents(CGColorRef color);
const double *CGColorGetComponents(CGColorRef color);
#endif

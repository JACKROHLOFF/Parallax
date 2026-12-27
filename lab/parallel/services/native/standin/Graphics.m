/* For native runs only: a color and a place */
#import <CoreGraphics/CoreGraphics.h>
#import <CoreLocation/CLLocation.h>
#include <stdlib.h>
struct CGColor { int count; double parts[4]; };
CGColorRef CGColorCreateGenericRGB(double r, double g, double b, double a) { CGColorRef c = malloc(sizeof *c); *c = (struct CGColor){1, {r, g, b, a}}; return c; }
CGColorRef CGColorRetain(CGColorRef c) { if (c) c->count++; return c; }
void CGColorRelease(CGColorRef c) { if (c && --c->count == 0) free(c); }
size_t CGColorGetNumberOfComponents(CGColorRef c) { return 4; }
const double *CGColorGetComponents(CGColorRef c) { return c->parts; }
@implementation CLLocation
- (instancetype)initWithLatitude:(double)latitude longitude:(double)longitude { if ((self = [super init])) _coordinate = (CLLocationCoordinate2D){latitude, longitude}; return self; }
- (CLLocationCoordinate2D)coordinate { return _coordinate; }
@end

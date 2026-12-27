#ifndef SVC_NATIVE_CLLOCATION_H_
#define SVC_NATIVE_CLLOCATION_H_
#import <Foundation/Foundation.h>
typedef struct { double latitude, longitude; } CLLocationCoordinate2D;
@interface CLLocation : NSObject { CLLocationCoordinate2D _coordinate; }
- (instancetype)initWithLatitude:(double)latitude longitude:(double)longitude;
- (CLLocationCoordinate2D)coordinate;
@end
#endif

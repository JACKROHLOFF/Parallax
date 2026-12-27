#import <Foundation/Foundation.h>
@interface Greeter : NSObject { NSString *_who; } - (instancetype) initWithName: (NSString *) n; - (NSString *) greet; - (void) fail; @end
@implementation Greeter
- (instancetype) initWithName: (NSString *) n { if ((self = [super init])) _who = [n copy]; return self; }
- (NSString *) greet { return [NSString stringWithFormat: @"Hello, %@", _who]; }
- (void) fail { [NSException raise: @"Failed" format: @"on purpose by %@", _who]; }
@end

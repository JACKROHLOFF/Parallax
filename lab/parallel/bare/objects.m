// The classes that libdispatch's objects have for Objective-C (queues.c makes the objects). They stay as long as the program, so counting them does nothing.
#import <objc/NSObject.h>
@interface OS_object : NSObject @end
@implementation OS_object
+ (void)load { }
- (instancetype)retain { return self; } - (oneway void)release { } - (instancetype)autorelease { return self; } - (unsigned long)retainCount { return 1; } - (BOOL)_tryRetain { return YES; } - (BOOL)_isDeallocating { return NO; } - (BOOL)allowsWeakReference { return YES; } - (BOOL)retainWeakReference { return YES; }
@end
#define CLASS(name, parent) @interface name : parent @end @implementation name + (void)load { } @end
CLASS(OS_dispatch_object, OS_object) CLASS(OS_dispatch_queue, OS_dispatch_object) CLASS(OS_dispatch_queue_serial, OS_dispatch_queue) CLASS(OS_dispatch_queue_concurrent, OS_dispatch_queue) CLASS(OS_dispatch_queue_main, OS_dispatch_queue_serial) CLASS(OS_dispatch_queue_global, OS_dispatch_queue_concurrent)
CLASS(OS_dispatch_source, OS_dispatch_object) CLASS(OS_dispatch_semaphore, OS_dispatch_object) CLASS(OS_dispatch_group, OS_dispatch_object) CLASS(OS_dispatch_data, OS_dispatch_object) CLASS(OS_xpc_object, OS_object)

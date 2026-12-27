/* What the factory's probe.m asks of CoreFoundation, over GNUstep's Foundation. Only for replay.sh. */
#pragma once
#import <Foundation/Foundation.h>
#include <pthread.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <ctype.h>
#define CFAbsoluteTimeGetCurrent() [NSDate timeIntervalSinceReferenceDate]
#define kCFRunLoopDefaultMode NSDefaultRunLoopMode
#define CFRunLoopRunInMode(mode, seconds, once) [[NSRunLoop currentRunLoop] runMode:(mode) beforeDate:[NSDate dateWithTimeIntervalSinceNow:(seconds)]]
#define pthread_main_np() (getpid() == (pid_t) syscall(SYS_gettid))
/* dictionaries whose keys are addresses */
#define CFMutableDictionaryRef NSMapTable*
#define kCFTypeDictionaryValueCallBacks 0
#define CFDictionaryCreateMutable(...) NSCreateMapTable(NSNonOwnedPointerMapKeyCallBacks, NSObjectMapValueCallBacks, 64)
#define CFDictionarySetValue(d, k, v) NSMapInsert(d, (const void*)(k), (const void*)(v))
#define CFDictionaryGetValue(d, k) NSMapGet(d, (const void*)(k))
#define CFDictionaryContainsKey(d, k) (NSMapGet(d, (const void*)(k)) != NULL)
#define CFDictionaryRemoveValue(d, k) NSMapRemove(d, (const void*)(k))
/* a CFTypeRef is whatever has no class here; only booleans are asked for by objects */
#define CFRelease(o) [(id)(o) release]
static inline CFTypeID CFGetTypeID(const void* o)
{
	id x = (id) o;
	const char* name = object_getClassName(x);

	if (strstr(name, "Bool") != NULL) return 1;
	return [x isKindOfClass:[NSString class]] ? 2 : [x isKindOfClass:[NSArray class]] ? 3 : [x isKindOfClass:[NSDictionary class]] ? 4 : [x isKindOfClass:[NSData class]] ? 5 : [x isKindOfClass:[NSNumber class]] ? 6 : [x isKindOfClass:[NSURL class]] ? 7 : 8;
}
#define CFBooleanGetTypeID() 1UL
#define CFStringGetTypeID() 2UL
#define CFArrayGetTypeID() 3UL
#define CFDictionaryGetTypeID() 4UL
#define CFDataGetTypeID() 5UL
#define CFNumberGetTypeID() 6UL
#define CFURLGetTypeID() 7UL
#define CFCopyTypeIDDescription(t) ((CFStringRef) [@"CFType" retain])
#define NSGetSizeAndAlignment(type, size, align) probe_size(type, size, align)
static inline const char* probe_size(const char* type, NSUInteger* size, NSUInteger* align)
{
	NSUInteger s, a;
	const char* next = (NSGetSizeAndAlignment)(type, size != NULL ? size : &s, align != NULL ? align : &a);

	while (*next >= '0' && *next <= '9') next++;   /* the old runtime writes offsets */
	return next;
}
@interface NSKeyedUnarchiver (Replay)
- (instancetype)initForReadingFromData:(NSData *)data error:(NSError **)error;
- (void)setRequiresSecureCoding:(BOOL)secure;
@end
@interface NSKeyedArchiver (Replay)
+ (NSData *)archivedDataWithRootObject:(id)object requiringSecureCoding:(BOOL)secure error:(NSError **)error;
@end

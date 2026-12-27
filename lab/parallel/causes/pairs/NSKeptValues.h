// Properties that macOS has and Darling has no use for yet: the value is kept with the object and given back, so that a program that sets one goes on.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>

// A number, a structure or a selector.
#define NS_KEPT_VALUE(type, getter, setter, start) \
- (type) getter { \
    type value = start; \
    [(NSValue *) objc_getAssociatedObject(self, @selector(getter)) getValue: &value]; \
    return value; \
} \
- (void) setter: (type) value { \
    objc_setAssociatedObject(self, @selector(getter), [NSValue valueWithBytes: &value objCType: @encode(type)], OBJC_ASSOCIATION_RETAIN_NONATOMIC); \
}

// An object. That it was set to nil is remembered as NSNull, so that it doesn't go back to what it started with.
#define NS_KEPT_OBJECT(type, getter, setter, policy, start) \
- (type) getter { \
    id value = objc_getAssociatedObject(self, @selector(getter)); \
    return value == nil ? (id) start : value == (id) [NSNull null] ? nil : value; \
} \
- (void) setter: (type) value { \
    objc_setAssociatedObject(self, @selector(getter), value ?: (id) [NSNull null], policy); \
}

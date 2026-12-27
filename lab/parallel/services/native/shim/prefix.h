/* What Apple's Foundation has and GNUstep's lacks, as far as framework code of Darling's asks for it. Included before every file of a native run. */
#ifndef SVC_NATIVE_PREFIX_H_
#define SVC_NATIVE_PREFIX_H_
#ifdef __OBJC__
#import <Foundation/Foundation.h>
#include <Block.h>
#include <dispatch/dispatch.h>
#include <objc/runtime.h>
#ifndef API_AVAILABLE
#define API_AVAILABLE(...)
#define API_UNAVAILABLE(...)
#define API_DEPRECATED(...)
#define API_DEPRECATED_WITH_REPLACEMENT(...)
#endif
#ifndef NS_AVAILABLE
#define NS_AVAILABLE(...)
#endif
#ifndef NS_NONATOMIC_IOSONLY
#define NS_NONATOMIC_IOSONLY atomic
#endif
#ifndef NS_ERROR_ENUM
#define NS_ERROR_ENUM_2(domain, name) enum name : NSInteger name; enum name : NSInteger
#define NS_ERROR_ENUM_1(domain) enum : NSInteger
#define NS_ERROR_ENUM_N(a, b, which, ...) which
#define NS_ERROR_ENUM(...) NS_ERROR_ENUM_N(__VA_ARGS__, NS_ERROR_ENUM_2, NS_ERROR_ENUM_1)(__VA_ARGS__)
#endif
#ifndef NS_CLOSED_ENUM
#define NS_CLOSED_ENUM NS_ENUM
#endif
#ifndef NS_EXTENSIBLE_STRING_ENUM
#define NS_EXTENSIBLE_STRING_ENUM
#endif
#ifndef NS_TYPED_CLOSED_ENUM
#define NS_TYPED_CLOSED_ENUM
#endif
#ifndef NS_SWIFT_SENDABLE
#define NS_SWIFT_SENDABLE
#define NS_SWIFT_UI_ACTOR
#define NS_SWIFT_UNAVAILABLE(...)
#define NS_SWIFT_ASYNC_NAME(...)
#define NS_SWIFT_DISABLE_ASYNC
#endif
#ifndef __MACTYPES__
#define __MACTYPES__
typedef int OSStatus, SInt32;
typedef unsigned UInt32, FourCharCode, OSType;
typedef unsigned char Boolean, UInt8;
typedef signed char SInt8;
typedef short SInt16, OSErr;
typedef unsigned short UInt16, UniChar;
typedef unsigned long long UInt64;
typedef long long SInt64;
typedef float Float32;
typedef double Float64;
typedef int Fixed;
#endif
#ifndef __CFBASE__
#define __CFBASE__
typedef long CFIndex;
typedef unsigned long CFOptionFlags, CFTypeID, CFHashCode;
typedef double CFTimeInterval, CFAbsoluteTime;
typedef const void *CFTypeRef;
#define CF_OPAQUE(name) typedef const struct __##name *name##Ref;
#define CF_OPAQUE_MUTABLE(name) typedef struct __##name *name##Ref;
CF_OPAQUE(CFString) CF_OPAQUE(CFArray) CF_OPAQUE(CFDictionary) CF_OPAQUE(CFData) CF_OPAQUE(CFNumber) CF_OPAQUE(CFBoolean) CF_OPAQUE(CFDate) CF_OPAQUE(CFURL) CF_OPAQUE(CFSet) CF_OPAQUE(CFAttributedString)
CF_OPAQUE(CFLocale) CF_OPAQUE(CFTimeZone) CF_OPAQUE(CFUUID) CF_OPAQUE(CFAllocator)
CF_OPAQUE_MUTABLE(CFBundle) CF_OPAQUE_MUTABLE(CFError) CF_OPAQUE_MUTABLE(CFRunLoopSource) CF_OPAQUE_MUTABLE(CFMessagePort) CF_OPAQUE_MUTABLE(CFMachPort) CF_OPAQUE_MUTABLE(CFReadStream) CF_OPAQUE_MUTABLE(CFWriteStream)
typedef struct __CFString *CFMutableStringRef;
typedef struct __CFData *CFMutableDataRef;
typedef struct __CFArray *CFMutableArrayRef;
typedef struct { CFIndex location, length; } CFRange;
typedef unsigned CFStringEncoding;
typedef CFTypeRef CFPropertyListRef;
typedef struct __CFDictionary *CFMutableDictionaryRef;
typedef unsigned char Byte;
typedef unsigned long ItemCount, ByteCount;
typedef char *Ptr;
typedef NSUInteger NSStringEnumerationOptions;
typedef struct OpaqueIconRef *IconRef;
typedef struct { NSInteger majorVersion, minorVersion, patchVersion; } NSOperatingSystemVersion;
typedef UInt32 IOItemCount;
typedef double CLLocationDegrees, CLLocationDistance, CLLocationAccuracy, CLLocationSpeed, CLLocationDirection;
typedef CFStringRef CFErrorDomain;
typedef struct ComponentRecord *Component;
typedef struct ComponentInstanceRecord *ComponentInstance;
typedef struct { UInt8 bLength, bDescriptorType; } IOUSBDescriptorHeader;
typedef int HRESULT;
typedef unsigned ULONG;
typedef void *LPVOID;
typedef struct { unsigned char bytes[16]; } REFIID;
typedef CFStringRef CFCalendarIdentifier, CFLocaleIdentifier, CFLocaleKey, CFRunLoopMode, CFNotificationName;
typedef struct { SInt64 timeValue; SInt32 timeScale, flags; } CVTime;
#ifndef CFSTR
#define CFSTR(text) ((CFStringRef) @text)
#endif
#define COREGRAPHICS_EXPORT extern
#ifndef CF_STRING_ENUM
#define CF_STRING_ENUM
#define CF_TYPED_ENUM
#define CF_TYPED_EXTENSIBLE_ENUM
#endif
typedef CFStringRef ODAuthenticationType;
typedef NSUInteger NSDataReadingOptions;
typedef struct AuthorizationCallbacks AuthorizationCallbacks;
typedef struct AuthorizationPluginInterface AuthorizationPluginInterface;
#define __OSX_AVAILABLE(...)
#define __IOS_AVAILABLE(...)
#define __TVOS_AVAILABLE(...)
#define __WATCHOS_AVAILABLE(...)
typedef struct __IOHIDDevice *IOHIDDeviceRef;
typedef struct __ODRecord *ODRecordRef;
typedef struct __ODNode *ODNodeRef;
typedef struct __ODQuery *ODQueryRef;
typedef CFStringRef ODRecordType, ODAttributeType;
typedef struct __OpaqueAuthorizationEngine *AuthorizationEngineRef;
typedef int errno_t;
typedef NSArray MPSImageBatch;
#define __OSX_AVAILABLE_STARTING(...)
#define __OSX_AVAILABLE_BUT_DEPRECATED(...)
typedef struct OpaqueWindowPtr *WindowRef;

typedef struct __TISInputSource *TISInputSourceRef;
typedef unsigned short UTF16Char;
typedef signed char SignedByte;
typedef double CLLocationSpeedAccuracy;
typedef int CGLineCap, CGLineJoin, CGBlendMode;
typedef struct { unsigned char hidden[4]; } NumVersion;
typedef int cpu_type_t, cpu_subtype_t, integer_t, kern_return_t, mach_error_t;
typedef unsigned natural_t, mach_port_t, task_id_token_t;
typedef uint64_t mach_vm_address_t, mach_vm_size_t;
typedef NSRectEdge CGRectEdge;
typedef unsigned MPSDataType;
#import <Foundation/NSMassFormatter.h>
#import <Foundation/NSLengthFormatter.h>
#import <Foundation/NSEnergyFormatter.h>
#include <xpc/xpc.h>
typedef struct ether_addr ether_addr_t;
typedef const char *AuthorizationString;
typedef CFStringRef SecKeyAlgorithm;
typedef unsigned long long NSAlignmentOptions;
typedef NSString *NSURLResourceKey;
typedef struct native_sec *sec_protocol_options_t, *sec_protocol_metadata_t;
typedef NSArray MPSShape;
typedef struct { unsigned char hidden[80]; } FSRef;
typedef struct { CFIndex version; void *a, *b, *c, *d; } CFArrayCallBacks;
#ifndef CGRECT_DEFINED
typedef NSRect CGRect;
typedef NSPoint CGPoint;
typedef NSSize CGSize;
typedef struct { CGFloat dx, dy; } CGVector;
typedef struct { CGFloat a, b, c, d, tx, ty; } CGAffineTransform;
#endif
typedef NSString *NSFileProtectionType, *NSErrorUserInfoKey;
typedef struct SecIdentity *SecIdentityRef;
typedef const struct AuthorizationOpaqueRef *AuthorizationRef;
typedef struct __SecCertificate *SecCertificateRef;
typedef struct __SecTrust *SecTrustRef;
typedef struct __SecKey *SecKeyRef;
typedef struct __SecAccessControl *SecAccessControlRef;
#endif
#ifndef FOUNDATION_EXPORT
#define FOUNDATION_EXPORT extern
#endif
#ifndef CF_EXPORT
#define CF_EXPORT extern
#endif
#ifndef CF_ENUM
#define CF_ENUM NS_ENUM
#define CF_OPTIONS NS_OPTIONS
#define CF_ASSUME_NONNULL_BEGIN NS_ASSUME_NONNULL_BEGIN
#define CF_ASSUME_NONNULL_END NS_ASSUME_NONNULL_END
#define CF_RETURNS_RETAINED
#define CF_RETURNS_NOT_RETAINED
#define CF_BRIDGED_TYPE(...)
#define CF_EXTERN_C_BEGIN
#define CF_IMPLICIT_BRIDGING_ENABLED
#define CF_IMPLICIT_BRIDGING_DISABLED
#define CF_EXTERN_C_END
#endif
#ifndef NS_REFINED_FOR_SWIFT
#define NS_REFINED_FOR_SWIFT
#endif
#ifndef NS_SWIFT_NAME
#define NS_SWIFT_NAME(...)
#endif
#ifndef NS_TYPED_EXTENSIBLE_ENUM
#define NS_TYPED_EXTENSIBLE_ENUM
#endif
#ifndef NS_TYPED_ENUM
#define NS_TYPED_ENUM
#endif
#ifndef NS_STRING_ENUM
#define NS_STRING_ENUM
#endif
#ifndef NS_EXTENSIBLE_STRING_ENUM
#define NS_EXTENSIBLE_STRING_ENUM
#endif
#ifndef NS_DESIGNATED_INITIALIZER
#define NS_DESIGNATED_INITIALIZER
#endif
#ifndef NS_UNAVAILABLE
#define NS_UNAVAILABLE
#endif
#ifndef NS_ASSUME_NONNULL_BEGIN
#define NS_ASSUME_NONNULL_BEGIN _Pragma("clang assume_nonnull begin")
#define NS_ASSUME_NONNULL_END _Pragma("clang assume_nonnull end")
#endif
#ifndef NS_CLASS_AVAILABLE
#define NS_CLASS_AVAILABLE(...)
#endif
#ifndef NS_ENUM_AVAILABLE
#define NS_ENUM_AVAILABLE(...)
#endif
#ifndef FOUNDATION_EXTERN
#define FOUNDATION_EXTERN extern
#endif
/* the parts of the runtime that gcc's has not */
typedef uintptr_t objc_AssociationPolicy;
enum { OBJC_ASSOCIATION_ASSIGN = 0, OBJC_ASSOCIATION_RETAIN_NONATOMIC = 1, OBJC_ASSOCIATION_COPY_NONATOMIC = 3, OBJC_ASSOCIATION_RETAIN = 01401, OBJC_ASSOCIATION_COPY = 01403 };
void objc_setAssociatedObject(id object, const void* key, id value, objc_AssociationPolicy policy);
id objc_getAssociatedObject(id object, const void* key);
id objc_storeWeak(id* location, id object);
id objc_loadWeak(id* location);
id objc_loadWeakRetained(id* location);
/* the main run loop, for code that hands it blocks */
typedef void* CFRunLoopRef;
#define kCFRunLoopCommonModes NSRunLoopCommonModes
#define CFRunLoopGetMain() ((CFRunLoopRef)NULL)
#define CFRunLoopPerformBlock(loop, mode, ...) dispatch_async(dispatch_get_main_queue(), __VA_ARGS__)
#define CFRunLoopWakeUp(loop) ((void)(loop))
#endif
#ifdef __OBJC__
// in Apple's headers nearly every class is a key or has a copy; there is nothing of it at run time
@interface NSObject (NativeCopying) <NSCopying>
@end
@class NSOrderedCollectionDifference<ObjectType>;
#if !defined(GS_HAVE_NSURLSESSION) || !GS_HAVE_NSURLSESSION
@class NSURLSessionTaskMetrics, NSURLSessionConfiguration;
@interface NSURLSession : NSObject @end
@interface NSURLSessionTask : NSObject @end
@interface NSURLSessionDataTask : NSURLSessionTask @end
@interface NSURLSessionDownloadTask : NSURLSessionTask @end
@interface NSURLSessionUploadTask : NSURLSessionDataTask @end
@protocol NSURLSessionDelegate <NSObject> @end
@protocol NSURLSessionTaskDelegate <NSURLSessionDelegate> @end
typedef NSInteger NSURLSessionAuthChallengeDisposition;
#endif
@class NSScriptObjectSpecifier, NSScriptCommand, NSCloseCommand, NSQuitCommand;
@interface NSUnitInformationStorage : NSUnit @end
typedef id ItemIdentifierType, SectionIdentifierType;   // (the factory's NSDiffableDataSource.h has them outside their class)
#ifndef __cplusplus
@protocol NSPortDelegate <NSObject> @end
#endif
@interface NSDateComponents (NativeCoding) <NSSecureCoding>
@end
#endif
#endif

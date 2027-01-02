// What machine.m uses of Apple's Virtualization framework and of the system below it, written down from the public documentation,
// and no more than that: see cocoa.h. tests/test_machine_source.py holds every name and type here against objc2's translation of the public SDK,
// if that is at hand (PARALLAX_OBJC2).
#pragma once
#include "cocoa.h"

// ---- C ----
typedef unsigned char uint8_t;
typedef unsigned int uint32_t;
typedef unsigned long long uint64_t;
struct sockaddr { uint8_t length, family; char data[14]; };
struct sockaddr_un { uint8_t length, family; char path[104]; };
enum { AF_UNIX = 1, SOCK_STREAM = 1, SHUT_RD = 0, SHUT_WR = 1, SHUT_RDWR = 2, SIGPIPE = 13, SIGTERM = 15, EINTR = 4, O_WRONLY = 1, O_CREAT = 0x200, O_TRUNC = 0x400 };
#define SIG_IGN ((void (*)(int))1)
int socket(int, int, int);
int bind(int, const struct sockaddr *, uint32_t);
int listen(int, int);
int accept(int, struct sockaddr *, uint32_t *);
int shutdown(int, int);
int close(int);
int dup(int);
int unlink(const char *);
int chmod(const char *, unsigned short);
int ftruncate(int, long long);
ssize_t read(int, void *, size_t);
int *__error(void);
#define errno (*__error())
void (*signal(int, void (*)(int)))(int);
void exit(int) __attribute__((noreturn));
int printf(const char *, ...) __attribute__((format(printf, 1, 2)));
int fflush(void *);
int atoi(const char *);
char *strchr(const char *, int);
int strncmp(const char *, const char *, size_t);
void *memset(void *, int, size_t);
char *strcpy(char *, const char *);
int pthread_detach(pthread_t);
void *malloc(size_t);
void free(void *);

typedef struct dispatch_queue_s *dispatch_queue_t;
typedef struct dispatch_source_s *dispatch_source_t;
extern struct dispatch_queue_s _dispatch_main_q;
extern const struct dispatch_source_type_s _dispatch_source_type_signal;
#define dispatch_get_main_queue() (&_dispatch_main_q)
void dispatch_async(dispatch_queue_t, void (^)(void));
dispatch_source_t dispatch_source_create(const struct dispatch_source_type_s *, unsigned long, unsigned long, dispatch_queue_t);
void dispatch_source_set_event_handler(dispatch_source_t, void (^)(void));
void dispatch_resume(dispatch_source_t);
void CFRunLoopRun(void);

// ---- Foundation ----
@class NSError, NSData;
typedef struct { NSInteger majorVersion, minorVersion, patchVersion; } NSOperatingSystemVersion;
@interface NSString (Files)
- (NSString *)stringByAppendingPathComponent:(NSString *)name;
@end
@interface NSURL : NSObject
+ (NSURL *)fileURLWithPath:(NSString *)path;
- (NSString *)absoluteString;
@end
@interface NSError : NSObject
- (NSInteger)code;
- (NSString *)domain;
- (NSDictionary *)userInfo;
- (NSString *)localizedDescription;
@end
@interface NSData : NSObject
+ (NSData *)dataWithContentsOfFile:(NSString *)path;
- (BOOL)writeToFile:(NSString *)path atomically:(BOOL)whole;
@end
@interface NSProgress : NSObject
- (double)fractionCompleted;
@end
@interface NSProcessInfo : NSObject
+ (NSProcessInfo *)processInfo;
- (id)beginActivityWithOptions:(uint64_t)options reason:(NSString *)reason;
@end
enum : uint64_t { NSActivityIdleSystemSleepDisabled = 1ULL << 20, NSActivitySuddenTerminationDisabled = 1ULL << 14, NSActivityAutomaticTerminationDisabled = 1ULL << 15 };
@interface NSTimer : NSObject
+ (NSTimer *)scheduledTimerWithTimeInterval:(double)seconds repeats:(BOOL)again block:(void (^)(NSTimer *))block;
@end

// ---- AppKit, for a machine that somebody wants to look at ----
@interface NSWindow (Shown)
- (void)setContentView:(NSView *)v;
- (void)center;
@end

// ---- Virtualization ----
@class VZVirtualMachine, VZVirtualMachineConfiguration, VZMacOSRestoreImage, VZVirtioSocketConnection;
@interface VZBootLoader : NSObject
@end
@interface VZMacOSBootLoader : VZBootLoader
@end
@interface VZMacHardwareModel : NSObject
- (id)initWithDataRepresentation:(NSData *)data;
- (NSData *)dataRepresentation;
- (BOOL)isSupported;
@end
@interface VZMacMachineIdentifier : NSObject
- (id)initWithDataRepresentation:(NSData *)data;
- (NSData *)dataRepresentation;
@end
@interface VZMacAuxiliaryStorage : NSObject
- (id)initCreatingStorageAtURL:(NSURL *)url hardwareModel:(VZMacHardwareModel *)model options:(NSUInteger)options error:(NSError **)error;
- (id)initWithURL:(NSURL *)url;
@end
enum { VZMacAuxiliaryStorageInitializationOptionAllowOverwrite = 1 };
@interface VZPlatformConfiguration : NSObject
@end
@interface VZMacPlatformConfiguration : VZPlatformConfiguration
- (void)setHardwareModel:(VZMacHardwareModel *)model;
- (void)setMachineIdentifier:(VZMacMachineIdentifier *)identifier;
- (void)setAuxiliaryStorage:(VZMacAuxiliaryStorage *)storage;
@end
@interface VZStorageDeviceAttachment : NSObject
@end
@interface VZDiskImageStorageDeviceAttachment : VZStorageDeviceAttachment
- (id)initWithURL:(NSURL *)url readOnly:(BOOL)readOnly cachingMode:(NSInteger)caching synchronizationMode:(NSInteger)synchronization error:(NSError **)error;
@end
enum { VZDiskImageCachingModeCached = 2, VZDiskImageSynchronizationModeFsync = 2, VZDiskImageSynchronizationModeNone = 3 };
@interface VZStorageDeviceConfiguration : NSObject
@end
@interface VZVirtioBlockDeviceConfiguration : VZStorageDeviceConfiguration
- (id)initWithAttachment:(VZStorageDeviceAttachment *)attachment;
@end
@interface VZNetworkDeviceAttachment : NSObject
@end
@interface VZNATNetworkDeviceAttachment : VZNetworkDeviceAttachment
@end
@interface VZNetworkDeviceConfiguration : NSObject
- (void)setAttachment:(VZNetworkDeviceAttachment *)attachment;
@end
@interface VZVirtioNetworkDeviceConfiguration : VZNetworkDeviceConfiguration
@end
@interface VZMacGraphicsDisplayConfiguration : NSObject
- (id)initWithWidthInPixels:(NSInteger)width heightInPixels:(NSInteger)height pixelsPerInch:(NSInteger)density;
@end
@interface VZGraphicsDeviceConfiguration : NSObject
@end
@interface VZMacGraphicsDeviceConfiguration : VZGraphicsDeviceConfiguration
- (void)setDisplays:(NSArray *)displays;
@end
@interface VZKeyboardConfiguration : NSObject
@end
@interface VZUSBKeyboardConfiguration : VZKeyboardConfiguration
@end
@interface VZPointingDeviceConfiguration : NSObject
@end
@interface VZUSBScreenCoordinatePointingDeviceConfiguration : VZPointingDeviceConfiguration
@end
@interface VZEntropyDeviceConfiguration : NSObject
@end
@interface VZVirtioEntropyDeviceConfiguration : VZEntropyDeviceConfiguration
@end
@interface VZSocketDeviceConfiguration : NSObject
@end
@interface VZVirtioSocketDeviceConfiguration : VZSocketDeviceConfiguration
@end
@interface VZVirtualMachineConfiguration : NSObject
+ (NSUInteger)minimumAllowedCPUCount;
+ (NSUInteger)maximumAllowedCPUCount;
+ (uint64_t)minimumAllowedMemorySize;
+ (uint64_t)maximumAllowedMemorySize;
- (void)setPlatform:(VZPlatformConfiguration *)platform;
- (void)setBootLoader:(VZBootLoader *)loader;
- (void)setCPUCount:(NSUInteger)n;
- (void)setMemorySize:(uint64_t)bytes;
- (void)setStorageDevices:(NSArray *)some;
- (void)setNetworkDevices:(NSArray *)some;
- (void)setGraphicsDevices:(NSArray *)some;
- (void)setKeyboards:(NSArray *)some;
- (void)setPointingDevices:(NSArray *)some;
- (void)setEntropyDevices:(NSArray *)some;
- (void)setSocketDevices:(NSArray *)some;
- (BOOL)validateWithError:(NSError **)error;
@end
@interface VZVirtualMachineStartOptions : NSObject
@end
@interface VZMacOSVirtualMachineStartOptions : VZVirtualMachineStartOptions
- (BOOL)setGuestProvisioningOptions:(id)options error:(NSError **)error; // macOS 27
@end
@interface VZMacGuestProvisioningOptions : NSObject // macOS 27, in the host and in the guest: looked up by name
- (void)setFullName:(NSString *)name;
- (void)setUsername:(NSString *)name;
- (void)setPassword:(NSString *)word;
- (void)setLogsInAutomatically:(BOOL)yes;
- (void)setEnablesRemoteLogin:(BOOL)yes;
@end
@interface VZVirtualMachine : NSObject
+ (BOOL)isSupported;
- (id)initWithConfiguration:(VZVirtualMachineConfiguration *)configuration;
- (void)setDelegate:(id)delegate;
- (NSArray *)socketDevices;
- (void)startWithOptions:(VZVirtualMachineStartOptions *)options completionHandler:(void (^)(NSError *))done;
- (void)stopWithCompletionHandler:(void (^)(NSError *))done;
- (BOOL)requestStopWithError:(NSError **)error;
@end
@interface VZVirtioSocketConnection : NSObject
- (int)fileDescriptor;
- (void)close;
@end
@interface VZVirtioSocketDevice : NSObject
- (void)connectToPort:(uint32_t)port completionHandler:(void (^)(VZVirtioSocketConnection *, NSError *))done;
@end
@interface VZMacOSConfigurationRequirements : NSObject
- (VZMacHardwareModel *)hardwareModel;
- (NSUInteger)minimumSupportedCPUCount;
- (uint64_t)minimumSupportedMemorySize;
@end
@interface VZMacOSRestoreImage : NSObject
+ (void)loadFileURL:(NSURL *)url completionHandler:(void (^)(VZMacOSRestoreImage *, NSError *))done;
- (NSString *)buildVersion;
- (NSOperatingSystemVersion)operatingSystemVersion;
- (VZMacOSConfigurationRequirements *)mostFeaturefulSupportedConfiguration;
@end
@interface VZMacOSInstaller : NSObject
- (id)initWithVirtualMachine:(VZVirtualMachine *)machine restoreImageURL:(NSURL *)url;
- (void)installWithCompletionHandler:(void (^)(NSError *))done;
- (NSProgress *)progress;
@end
@interface VZVirtualMachineView : NSView
- (void)setVirtualMachine:(VZVirtualMachine *)machine;
- (void)setCapturesSystemKeys:(BOOL)yes;
@end

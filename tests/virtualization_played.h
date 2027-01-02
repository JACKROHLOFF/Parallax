// In place of parallax/inside/virtualization.h: the same classes, played, so that parallax/inside/machine.m itself runs on Darling's Foundation on Linux
// (tests/test_machine_played.py puts the two beside each other). The declarations of the real header are used, so the played classes have to fit them.
//
// What the machine "is" stands in files: $PLAYED/calls is what was asked of the framework, $PLAYED/agent-7311 and -7312 are the sockets of agents
// that stand in for those inside. Nothing here is Apple's, and nothing here shows that the real framework behaves like this.
#import <Foundation/Foundation.h>
#include <dispatch/dispatch.h>
#include <errno.h>
#include <fcntl.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <pthread.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

extern void *objc_autoreleasePoolPush(void);
extern void objc_autoreleasePoolPop(void *);

// machine.m's own form of an address is a Mac's. Here it goes to Linux, which has a family of two bytes and no length
struct mac_address { unsigned char length, family; char path[104]; };
#define sockaddr_un mac_address
struct linux_address { unsigned short family; char path[108]; };
static struct linux_address here_as(const char *path) {
    struct linux_address at = {1, {0}};
    strncpy(at.path, path, sizeof at.path - 1);
    return at;
}
static int played_bind(int s, const struct sockaddr *to, unsigned size) {
    const struct mac_address *mac = (const void *)to;
    if (mac->length != sizeof *mac || mac->family != 1) abort();
    struct linux_address at = here_as(mac->path);
    return bind(s, (void *)&at, sizeof at);
}
#define bind played_bind

@interface NSView : NSObject
@end
// A window is nothing that this can show
@interface NSWindow : NSObject
- (id)initWithContentRect:(NSRect)r styleMask:(NSUInteger)m backing:(NSUInteger)b defer:(BOOL)d;
- (void)setReleasedWhenClosed:(BOOL)b; - (void)setTitle:(NSString *)t; - (void)setContentView:(NSView *)v; - (void)center; - (void)makeKeyAndOrderFront:(id)s;
@end
@interface NSApplication : NSObject
+ (NSApplication *)sharedApplication; - (BOOL)setActivationPolicy:(NSInteger)p; - (void)activateIgnoringOtherApps:(BOOL)b; - (void)run;
@end

@DECLARATIONS@

static void called(NSString *format, ...) {
    va_list rest;
    va_start(rest, format);
    NSString *text = [[NSString alloc] initWithFormat:format arguments:rest];
    va_end(rest);
    FILE *to = fopen([[NSString stringWithFormat:@"%s/calls", getenv("PLAYED")] UTF8String], "a");
    fprintf(to, "%s\n", [text UTF8String]);
    fclose(to);
}
static BOOL plan(const char *what) { const char *its = getenv("PLAN"); return its && strstr(its, what); }
static NSError *trouble(NSString *what) { return [NSError errorWithDomain:@"VZErrorDomain" code:2 userInfo:@{NSLocalizedDescriptionKey: what}]; }

@implementation NSView
- (id)initWithFrame:(NSRect)r { return [self init]; }
@end
@implementation VZBootLoader @end
@implementation VZMacOSBootLoader @end
@implementation VZPlatformConfiguration @end
@implementation VZStorageDeviceAttachment @end
@implementation VZStorageDeviceConfiguration @end
@implementation VZNetworkDeviceAttachment @end
@implementation VZNATNetworkDeviceAttachment @end
@implementation VZNetworkDeviceConfiguration
- (void)setAttachment:(VZNetworkDeviceAttachment *)a { called(@"network %@", [a class]); }
@end
@implementation VZVirtioNetworkDeviceConfiguration @end
@implementation VZGraphicsDeviceConfiguration @end
@implementation VZKeyboardConfiguration @end
@implementation VZUSBKeyboardConfiguration @end
@implementation VZPointingDeviceConfiguration @end
@implementation VZUSBScreenCoordinatePointingDeviceConfiguration @end
@implementation VZEntropyDeviceConfiguration @end
@implementation VZVirtioEntropyDeviceConfiguration @end
@implementation VZSocketDeviceConfiguration @end
@implementation VZVirtioSocketDeviceConfiguration @end
@implementation VZVirtualMachineStartOptions @end
@implementation VZMacHardwareModel { NSData *own; }
- (id)initWithDataRepresentation:(NSData *)d { self = [super init]; own = [d copy]; return [d isEqual:[@"a model" dataUsingEncoding:NSUTF8StringEncoding]] ? self : nil; }
- (NSData *)dataRepresentation { return own; }
- (BOOL)isSupported { return !plan("old mac"); }
@end
@implementation VZMacMachineIdentifier { NSData *own; }
- (id)init { self = [super init]; own = [[@"its identity" dataUsingEncoding:NSUTF8StringEncoding] retain]; return self; }
- (id)initWithDataRepresentation:(NSData *)d { self = [super init]; own = [d copy]; called(@"identity %@", [[[NSString alloc] initWithData:d encoding:NSUTF8StringEncoding] autorelease]); return self; }
- (NSData *)dataRepresentation { return own; }
@end
@implementation VZMacAuxiliaryStorage
- (id)initCreatingStorageAtURL:(NSURL *)u hardwareModel:(VZMacHardwareModel *)m options:(NSUInteger)o error:(NSError **)e {
    if (!m || o != 1) abort();
    [@"auxiliary" writeToFile:[u path] atomically:NO encoding:NSUTF8StringEncoding error:NULL];
    return [self init];
}
- (id)initWithURL:(NSURL *)u { called(@"auxiliary %@", [[u path] lastPathComponent]); return [self init]; }
@end
@implementation VZMacPlatformConfiguration
- (void)setHardwareModel:(VZMacHardwareModel *)m { if (![m isKindOfClass:[VZMacHardwareModel class]]) abort(); }
- (void)setMachineIdentifier:(VZMacMachineIdentifier *)i { if (![i isKindOfClass:[VZMacMachineIdentifier class]]) abort(); }
- (void)setAuxiliaryStorage:(VZMacAuxiliaryStorage *)s { if (![s isKindOfClass:[VZMacAuxiliaryStorage class]]) abort(); }
@end
@implementation VZDiskImageStorageDeviceAttachment
- (id)initWithURL:(NSURL *)u readOnly:(BOOL)r cachingMode:(NSInteger)c synchronizationMode:(NSInteger)s error:(NSError **)e {
    if (![[NSFileManager defaultManager] fileExistsAtPath:[u path]]) { *e = trouble(@"no disk"); return nil; }
    called(@"disk %@ readOnly=%d caching=%ld sync=%ld", [[u path] lastPathComponent], r, (long)c, (long)s);
    return [self init];
}
@end
@implementation VZVirtioBlockDeviceConfiguration
- (id)initWithAttachment:(VZStorageDeviceAttachment *)a { return a ? [self init] : nil; }
@end
@implementation VZMacGraphicsDisplayConfiguration
- (id)initWithWidthInPixels:(NSInteger)w heightInPixels:(NSInteger)h pixelsPerInch:(NSInteger)d { called(@"display %ldx%ld", (long)w, (long)h); return [self init]; }
@end
@implementation VZMacGraphicsDeviceConfiguration
- (void)setDisplays:(NSArray *)d { if ([d count] != 1) abort(); }
@end
@implementation VZVirtualMachineConfiguration { int given; }
+ (NSUInteger)minimumAllowedCPUCount { return 1; }
+ (NSUInteger)maximumAllowedCPUCount { return 14; }
+ (uint64_t)minimumAllowedMemorySize { return 1ull << 30; }
+ (uint64_t)maximumAllowedMemorySize { return 24ull << 30; }
- (void)setPlatform:(VZPlatformConfiguration *)p { given |= 1; }
- (void)setBootLoader:(VZBootLoader *)l { given |= 2; }
- (void)setCPUCount:(NSUInteger)n { called(@"cpus %lu", (unsigned long)n); }
- (void)setMemorySize:(uint64_t)n { called(@"memory %llu", n >> 30); }
- (void)setStorageDevices:(NSArray *)a { given |= [a count] == 1 ? 4 : 0; }
- (void)setNetworkDevices:(NSArray *)a {}
- (void)setGraphicsDevices:(NSArray *)a { given |= [a count] == 1 ? 8 : 0; }
- (void)setKeyboards:(NSArray *)a {}
- (void)setPointingDevices:(NSArray *)a {}
- (void)setEntropyDevices:(NSArray *)a {}
- (void)setSocketDevices:(NSArray *)a { given |= [a count] == 1 ? 16 : 0; }
- (BOOL)validateWithError:(NSError **)e { if (given == 31 && !plan("invalid")) return YES; *e = trouble(@"Invalid virtual machine configuration.\nReally."); return NO; }
@end
@implementation VZMacGuestProvisioningOptions { @public NSString *user, *word; BOOL in; }
- (void)setFullName:(NSString *)n {}
- (void)setUsername:(NSString *)n { user = [n copy]; }
- (void)setPassword:(NSString *)w { word = [w copy]; }
- (void)setLogsInAutomatically:(BOOL)y { in = y; }
- (void)setEnablesRemoteLogin:(BOOL)y { if (y) abort(); }
@end
@implementation VZMacOSVirtualMachineStartOptions
- (BOOL)setGuestProvisioningOptions:(id)o error:(NSError **)e { VZMacGuestProvisioningOptions *p = o; called(@"first %@ %@ %d", p->user, p->word, p->in); return YES; }
@end
@implementation VZVirtioSocketConnection { @public int own; }
- (int)fileDescriptor { return own; }
- (void)close { if (own >= 0) close(own); own = -1; }
- (void)dealloc { [self close]; called(@"connection gone"); [super dealloc]; }
@end
@implementation VZVirtioSocketDevice
- (void)connectToPort:(uint32_t)port completionHandler:(void (^)(VZVirtioSocketConnection *, NSError *))done {
    if (![NSThread isMainThread]) abort();  // the framework wants each call on the machine's queue, which is the main one
    done = [done copy];
    dispatch_async(dispatch_get_main_queue(), ^{
        struct linux_address at = here_as([[NSString stringWithFormat:@"%s/agent-%u", getenv("PLAYED"), port] UTF8String]);
        int own = socket(1, 1, 0);
        if (connect(own, (void *)&at, sizeof at)) { close(own); done(nil, trouble(@"Connection reset by peer")); }
        else { VZVirtioSocketConnection *c = [[VZVirtioSocketConnection alloc] init]; c->own = own; called(@"connection made"); done(c, nil); [c release]; }  // it lives only as long as somebody keeps it
        [done release];
    });
}
@end
@implementation VZVirtualMachine { id watcher; NSArray *devices; }
+ (BOOL)isSupported { return YES; }
- (id)initWithConfiguration:(VZVirtualMachineConfiguration *)c { self = [super init]; devices = [[NSArray alloc] initWithObjects:[[[VZVirtioSocketDevice alloc] init] autorelease], nil]; return c ? self : nil; }
- (void)setDelegate:(id)d { watcher = d; }
- (NSArray *)socketDevices { return devices; }
- (void)startWithOptions:(VZVirtualMachineStartOptions *)o completionHandler:(void (^)(NSError *))done {
    done = [done copy];
    dispatch_async(dispatch_get_main_queue(), ^{
        done(plan("won't start") ? trouble(@"Internal Virtualization error.") : nil);
        [NSTimer scheduledTimerWithTimeInterval:0.05 target:self selector:@selector(look:) userInfo:nil repeats:YES];
    });
}
- (void)look:(NSTimer *)t {
    NSString *state = [NSString stringWithContentsOfFile:[NSString stringWithFormat:@"%s/power", getenv("PLAYED")] encoding:NSUTF8StringEncoding error:NULL];
    if (state) [t invalidate];
    if ([state hasPrefix:@"off"]) [watcher guestDidStopVirtualMachine:self];
    if ([state hasPrefix:@"broken"]) [watcher virtualMachine:self didStopWithError:trouble(@"The virtual machine stopped unexpectedly.")];
}
- (void)stopWithCompletionHandler:(void (^)(NSError *))done { called(@"stop"); done = [done copy]; dispatch_async(dispatch_get_main_queue(), ^{ done(nil); }); }
- (BOOL)requestStopWithError:(NSError **)e { return YES; }
@end
@implementation VZMacOSConfigurationRequirements
- (VZMacHardwareModel *)hardwareModel { return [[[VZMacHardwareModel alloc] initWithDataRepresentation:[@"a model" dataUsingEncoding:NSUTF8StringEncoding]] autorelease]; }
- (NSUInteger)minimumSupportedCPUCount { return 2; }
- (uint64_t)minimumSupportedMemorySize { return 4ull << 30; }
@end
@implementation VZMacOSRestoreImage
+ (void)loadFileURL:(NSURL *)u completionHandler:(void (^)(VZMacOSRestoreImage *, NSError *))done {
    done = [done copy];
    dispatch_async(dispatch_get_global_queue(0, 0), ^{  // on some other queue, as the documentation says
        NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
        if ([[NSFileManager defaultManager] fileExistsAtPath:[u path]]) done([[[VZMacOSRestoreImage alloc] init] autorelease], nil);
        else done(nil, trouble(@"The restore image failed to load."));
        [pool release];
    });
}
- (NSString *)buildVersion { return @"24G90"; }
- (NSOperatingSystemVersion)operatingSystemVersion { return (NSOperatingSystemVersion){15, 6, 1}; }
- (VZMacOSConfigurationRequirements *)mostFeaturefulSupportedConfiguration { return [[[VZMacOSConfigurationRequirements alloc] init] autorelease]; }
@end
@implementation VZMacOSInstaller { NSProgress *progress; }
- (id)initWithVirtualMachine:(VZVirtualMachine *)m restoreImageURL:(NSURL *)u { self = [super init]; progress = [[NSProgress progressWithTotalUnitCount:100] retain]; return m && u ? self : nil; }
- (void)installWithCompletionHandler:(void (^)(NSError *))done {
    if (![NSThread isMainThread]) abort();
    done = [done copy];
    [progress setCompletedUnitCount:42];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (plan("slowly") ? 3 : 0) * NSEC_PER_SEC), dispatch_get_main_queue(), ^{ done(plan("unsigned") ? trouble(@"The requested build isn't signed") : nil); });
}
- (NSProgress *)progress { return progress; }
@end
@implementation VZVirtualMachineView
- (void)setVirtualMachine:(VZVirtualMachine *)m {}
- (void)setCapturesSystemKeys:(BOOL)y {}
@end

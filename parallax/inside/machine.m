// machine: one macOS in Apple's Virtualization framework, without a window and without a click. Parallax starts it; see machines.py.
//
//   machine check                                    what this Mac allows
//   machine image FILE                               which macOS is in this restore image, and can it run here
//   machine install FOLDER FILE disk=GB              makes a machine in FOLDER from it
//   machine run FOLDER [KEY=VALUE...]                runs it until it shuts down, or until this program gets SIGTERM
//       cpus=4 memory=6 (GB)  network=yes  window=yes  first=NAME (macOS 27 and newer: set up this user at the first start, password in $PARALLAX_WORD)
//
// Every answer is one line, KEY VALUE, so that no program has to read prose. The last one is "done" or "failed WHY".
// While the machine runs, FOLDER/root.sock and FOLDER/user.sock lead to agent.c inside it: one connection there is one connection here.
//
// Built without Apple's SDK, like the explorer: virtualization.h says what is used. What is newer than the oldest macOS
// that this runs on is looked up by name, so a Mac that lacks it can still do the rest.
#include "virtualization.h"

enum { ROOT_PORT = 7311, USER_PORT = 7312 };

static NSString *folder;
static id keep[16];  // whatever has to live as long as the program
static int kept;
static VZVirtualMachine *machine;
static int ending;

static void say(const char *key, NSString *value) {
    printf("%s %s\n", key, value ? [value UTF8String] : "");
    fflush(NULL);
}

static void fail(NSString *why) __attribute__((noreturn));
static void fail(NSString *why) {
    // One line, whatever it says
    say("failed", [[why componentsSeparatedByString:@"\n"] componentsJoinedByString:@" | "]);
    exit(1);
}

static NSString *told(NSError *error) {
    return error ? [NSString stringWithFormat:@"%@ %ld: %@ %@", [error domain], (long)[error code], [error localizedDescription], [error userInfo]] : @"no reason given";
}

static id held(id thing) {
    if (kept < 16) keep[kept++] = [thing retain];
    return thing;
}

static NSString *file(NSString *name) { return [folder stringByAppendingPathComponent:name]; }
static NSURL *at(NSString *name) { return [NSURL fileURLWithPath:file(name)]; }
static id fresh(Class c) { return [[[c alloc] init] autorelease]; }
static NSArray *only(id one) { return [NSArray arrayWithObjects:&one count:1]; }

// ---- KEY=VALUE ----

static int words;
static char **word;

static const char *given(const char *key) {
    size_t n = strlen(key);
    for (int i = 0; i < words; i++)
        if (!strncmp(word[i], key, n) && word[i][n] == '=') return word[i] + n + 1;
    return NULL;
}

static long number(const char *key, long otherwise) {
    const char *value = given(key);
    return value ? atoi(value) : otherwise;
}

static BOOL yes(const char *key) {
    const char *value = given(key);
    return value && !strcmp(value, "yes");
}

// ---- the machine as the framework wants it described ----

static VZVirtualMachineConfiguration *described(VZMacHardwareModel *model, BOOL isNew) {
    NSError *error = nil;
    VZMacPlatformConfiguration *platform = fresh([VZMacPlatformConfiguration class]);
    VZMacMachineIdentifier *identity;
    VZMacAuxiliaryStorage *storage;
    if (isNew) {
        identity = fresh([VZMacMachineIdentifier class]);
        if (![[identity dataRepresentation] writeToFile:file(@"identity") atomically:YES]) fail(@"can't write into the folder");
        storage = [[VZMacAuxiliaryStorage alloc] initCreatingStorageAtURL:at(@"auxiliary") hardwareModel:model options:VZMacAuxiliaryStorageInitializationOptionAllowOverwrite error:&error];
        if (!storage) fail(told(error));
    } else {
        NSData *known = [NSData dataWithContentsOfFile:file(@"identity")];
        identity = known ? [[VZMacMachineIdentifier alloc] initWithDataRepresentation:known] : nil;
        if (!identity) fail(@"the file identity is missing or broken");
        storage = [[VZMacAuxiliaryStorage alloc] initWithURL:at(@"auxiliary")];
    }
    [platform setHardwareModel:model];
    [platform setMachineIdentifier:identity];
    [platform setAuxiliaryStorage:storage];

    VZVirtualMachineConfiguration *all = fresh([VZVirtualMachineConfiguration class]);
    [all setPlatform:platform];
    [all setBootLoader:fresh([VZMacOSBootLoader class])];
    [all setCPUCount:number("cpus", 4)];
    [all setMemorySize:(uint64_t)number("memory", 6) << 30];
    // A throwaway copy needs no care for a power cut. What becomes the original does.
    VZDiskImageStorageDeviceAttachment *disk = [[VZDiskImageStorageDeviceAttachment alloc] initWithURL:at(@"disk.img") readOnly:NO cachingMode:VZDiskImageCachingModeCached
        synchronizationMode:yes("throwaway") ? VZDiskImageSynchronizationModeNone : VZDiskImageSynchronizationModeFsync error:&error];
    if (!disk) fail(told(error));
    [all setStorageDevices:only([[[VZVirtioBlockDeviceConfiguration alloc] initWithAttachment:disk] autorelease])];
    if (yes("network")) {
        VZVirtioNetworkDeviceConfiguration *net = fresh([VZVirtioNetworkDeviceConfiguration class]);
        [net setAttachment:fresh([VZNATNetworkDeviceAttachment class])];
        [all setNetworkDevices:only(net)];
    }
    // A screen has to be there even if nobody looks: without one nobody is signed in, and AppKit has no window server
    VZMacGraphicsDeviceConfiguration *graphics = fresh([VZMacGraphicsDeviceConfiguration class]);
    [graphics setDisplays:only([[[VZMacGraphicsDisplayConfiguration alloc] initWithWidthInPixels:2880 heightInPixels:1800 pixelsPerInch:220] autorelease])];
    [all setGraphicsDevices:only(graphics)];
    [all setKeyboards:only(fresh([VZUSBKeyboardConfiguration class]))];
    [all setPointingDevices:only(fresh([VZUSBScreenCoordinatePointingDeviceConfiguration class]))];
    [all setEntropyDevices:only(fresh([VZVirtioEntropyDeviceConfiguration class]))];
    [all setSocketDevices:only(fresh([VZVirtioSocketDeviceConfiguration class]))];
    if (![all validateWithError:&error]) fail(told(error));
    return all;
}

// ---- the two lines into it ----

struct way { int from, to; struct pair *pair; };
struct pair { struct way ways[2]; int left; VZVirtioSocketConnection *there; };

static void *pour(void *what) {
    struct way *way = what;
    char piece[1 << 16];
    for (;;) {
        ssize_t n = read(way->from, piece, sizeof piece);
        if (n < 0 && errno == EINTR) continue;
        ssize_t sent = 0;
        while (n > 0 && sent < n) {
            ssize_t m = write(way->to, piece + sent, n - sent);
            if (m < 0 && errno == EINTR) continue;
            if (m <= 0) break;
            sent += m;
        }
        if (n <= 0 || sent < n) {
            // Nothing more goes this way. If the far end is gone, nothing more needs to be read either.
            shutdown(way->to, SHUT_WR);
            if (n > 0) shutdown(way->from, SHUT_RD);
            break;
        }
    }
    struct pair *pair = way->pair;
    if (__sync_sub_and_fetch(&pair->left, 1) == 0) {
        close(pair->ways[0].from);
        close(pair->ways[0].to);
        dispatch_async(dispatch_get_main_queue(), ^{
            [pair->there close];
            [pair->there release];
            free(pair);
        });
    }
    return NULL;
}

static void join(int here, VZVirtioSocketConnection *there) {
    struct pair *pair = malloc(sizeof *pair);
    int far = dup([there fileDescriptor]);  // the connection closes its own when it goes
    pair->there = [there retain];
    pair->left = 2;
    pair->ways[0] = (struct way){here, far, pair};
    pair->ways[1] = (struct way){far, here, pair};
    for (int i = 0; i < 2; i++) {
        pthread_t thread;
        if (pthread_create(&thread, NULL, pour, &pair->ways[i])) fail(@"no more threads");
        pthread_detach(thread);
    }
}

struct door { int socket; uint32_t port; };

static void *wait_at(void *what) {
    struct door *door = what;
    uint32_t port = door->port;
    for (;;) {
        int here = accept(door->socket, NULL, NULL);
        if (here < 0) {
            usleep(10000);
            continue;
        }
        dispatch_async(dispatch_get_main_queue(), ^{
            NSArray *devices = [machine socketDevices];
            if (![devices count]) {
                close(here);
                return;
            }
            [(VZVirtioSocketDevice *)[devices objectAtIndex:0] connectToPort:port completionHandler:^(VZVirtioSocketConnection *there, NSError *error) {
                if (there) join(here, there);
                else close(here);  // nobody answers yet: whoever asks sees the line close and tries again
            }];
        });
    }
}

static void open_door(NSString *name, uint32_t port) {
    const char *path = [file(name) UTF8String];
    struct sockaddr_un where;
    memset(&where, 0, sizeof where);
    if (strlen(path) >= sizeof where.path) fail(@"the folder's path is too long for a socket: 103 characters at most");
    where.length = sizeof where;
    where.family = AF_UNIX;
    strcpy(where.path, path);
    unlink(path);
    struct door *door = malloc(sizeof *door);
    door->port = port;
    door->socket = socket(AF_UNIX, SOCK_STREAM, 0);
    // Whoever may open this file is root in the machine
    if (door->socket < 0 || bind(door->socket, (struct sockaddr *)&where, sizeof where) || chmod(path, 0600) || listen(door->socket, 64)) fail([NSString stringWithFormat:@"no socket at %s", path]);
    pthread_t thread;
    if (pthread_create(&thread, NULL, wait_at, door)) fail(@"no more threads");
    pthread_detach(thread);
}

// ---- running ----

@interface Watcher : NSObject
@end
@implementation Watcher
- (void)guestDidStopVirtualMachine:(VZVirtualMachine *)which {
    say("done", nil);
    exit(0);
}
- (void)virtualMachine:(VZVirtualMachine *)which didStopWithError:(NSError *)error {
    fail(told(error));
}
@end

static void finish(void) {
    if (ending++) return;
    [machine stopWithCompletionHandler:^(NSError *error) {
        if (error) fail(told(error));
        say("done", nil);
        exit(0);
    }];
}

static void loop(BOOL window) {
    if (!window) {
        CFRunLoopRun();
        return;
    }
    NSApplication *app = [NSApplication sharedApplication];
    [app setActivationPolicy:0];
    NSRect size = {{0, 0}, {1440, 900}};
    NSWindow *pane = held([[NSWindow alloc] initWithContentRect:size styleMask:1 | 2 | 4 | 8 backing:2 defer:NO]);
    VZVirtualMachineView *view = [[VZVirtualMachineView alloc] initWithFrame:size];
    [view setVirtualMachine:machine];
    [view setCapturesSystemKeys:YES];
    [pane setReleasedWhenClosed:NO];
    [pane setTitle:folder];
    [pane setContentView:view];
    [pane center];
    [pane makeKeyAndOrderFront:nil];
    [app activateIgnoringOtherApps:YES];
    [app run];
}

static void run(void) {
    NSData *known = [NSData dataWithContentsOfFile:file(@"model")];
    VZMacHardwareModel *model = known ? [[VZMacHardwareModel alloc] initWithDataRepresentation:known] : nil;
    if (!model) fail(@"there is no machine in this folder");
    if (![model isSupported]) fail(@"this Mac can't run this machine's model");
    machine = [[VZVirtualMachine alloc] initWithConfiguration:described(model, NO)];
    [machine setDelegate:held([[Watcher alloc] init])];

    VZMacOSVirtualMachineStartOptions *options = fresh([VZMacOSVirtualMachineStartOptions class]);
    const char *name = given("first"), *password = getenv("PARALLAX_WORD");
    if (name) {
        Class kind = objc_getClass("VZMacGuestProvisioningOptions");
        if (!kind || ![options respondsToSelector:@selector(setGuestProvisioningOptions:error:)]) fail(@"this macOS can't set up a user from outside: that needs macOS 27 here");
        if (!password || !*password) fail(@"PARALLAX_WORD is empty");
        NSError *error = nil;
        VZMacGuestProvisioningOptions *user = fresh(kind);
        [user setFullName:[NSString stringWithUTF8String:name]];
        [user setUsername:[NSString stringWithUTF8String:name]];
        [user setPassword:[NSString stringWithUTF8String:password]];
        [user setLogsInAutomatically:YES];
        [user setEnablesRemoteLogin:NO];
        if (![options setGuestProvisioningOptions:user error:&error]) fail(told(error));
    }
    unsetenv("PARALLAX_WORD");

    signal(SIGTERM, SIG_IGN);  // the source below hears it all the same
    dispatch_source_t term = dispatch_source_create(&_dispatch_source_type_signal, SIGTERM, 0, dispatch_get_main_queue());
    dispatch_source_set_event_handler(term, ^{ finish(); });
    dispatch_resume(term);

    open_door(@"root.sock", ROOT_PORT);
    open_door(@"user.sock", USER_PORT);
    [machine startWithOptions:options completionHandler:^(NSError *error) {
        if (error) fail(told(error));
        say("running", folder);
    }];
    loop(yes("window"));
}

// ---- making one ----

static void looked(VZMacOSRestoreImage *image, NSError *error, BOOL install, NSURL *url) {
    if (!image) fail(told(error));
    NSOperatingSystemVersion v = [image operatingSystemVersion];
    say("version", [NSString stringWithFormat:@"%ld.%ld.%ld", (long)v.majorVersion, (long)v.minorVersion, (long)v.patchVersion]);
    say("build", [image buildVersion]);
    VZMacOSConfigurationRequirements *needs = [image mostFeaturefulSupportedConfiguration];
    if (!needs || ![[needs hardwareModel] isSupported]) fail(@"this Mac can't run this macOS in a machine");
    say("cpus", [NSString stringWithFormat:@"%lu", (unsigned long)[needs minimumSupportedCPUCount]]);
    say("memory", [NSString stringWithFormat:@"%llu", [needs minimumSupportedMemorySize] >> 20]);
    if (!install) {
        say("done", nil);
        exit(0);
    }
    VZMacHardwareModel *model = [needs hardwareModel];
    if (![[model dataRepresentation] writeToFile:file(@"model") atomically:YES]) fail(@"can't write into the folder");
    int disk = open([file(@"disk.img") UTF8String], O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (disk < 0 || ftruncate(disk, (long long)number("disk", 60) << 30)) fail(@"can't make the disk");  // takes only the room that is written to
    close(disk);
    machine = [[VZVirtualMachine alloc] initWithConfiguration:described(model, YES)];
    VZMacOSInstaller *installer = held([[VZMacOSInstaller alloc] initWithVirtualMachine:machine restoreImageURL:url]);
    __block int last = -1;
    [NSTimer scheduledTimerWithTimeInterval:2 repeats:YES block:^(NSTimer *timer) {
        int now = (int)([[installer progress] fractionCompleted] * 100);
        if (now != last) say("progress", [NSString stringWithFormat:@"%d", now]);
        last = now;
    }];
    [installer installWithCompletionHandler:^(NSError *wrong) {
        if (wrong) fail(told(wrong));
        say("done", nil);
        exit(0);
    }];
}

static void look_at(const char *path, BOOL install) {
    NSURL *url = held([NSURL fileURLWithPath:[NSString stringWithUTF8String:path]]);
    [VZMacOSRestoreImage loadFileURL:url completionHandler:^(VZMacOSRestoreImage *image, NSError *error) {
        [image retain];
        [error retain];
        dispatch_async(dispatch_get_main_queue(), ^{ looked(image, error, install, url); });
    }];
    CFRunLoopRun();
}

int main(int argc, char **argv) {
    void *pool = objc_autoreleasePoolPush();
    const char *what = argc > 1 ? argv[1] : "";
    signal(SIGPIPE, SIG_IGN);
    words = argc;
    word = argv;
    held([[NSProcessInfo processInfo] beginActivityWithOptions:NSActivityIdleSystemSleepDisabled | NSActivitySuddenTerminationDisabled | NSActivityAutomaticTerminationDisabled reason:@"a macOS machine is at work"]);
    if (!strcmp(what, "check")) {
        say("supported", [VZVirtualMachine isSupported] ? @"yes" : @"no");
        say("cpus", [NSString stringWithFormat:@"%lu", (unsigned long)[VZVirtualMachineConfiguration maximumAllowedCPUCount]]);
        say("memory", [NSString stringWithFormat:@"%llu", [VZVirtualMachineConfiguration maximumAllowedMemorySize] >> 20]);
        say("provisioning", objc_getClass("VZMacGuestProvisioningOptions") ? @"yes" : @"no");
        say("done", nil);
    } else if (!strcmp(what, "image") && argc > 2) {
        look_at(argv[2], NO);
    } else if (!strcmp(what, "install") && argc > 3) {
        folder = held([NSString stringWithUTF8String:argv[2]]);
        look_at(argv[3], YES);
    } else if (!strcmp(what, "run") && argc > 2) {
        folder = held([NSString stringWithUTF8String:argv[2]]);
        run();
    } else {
        fail(@"machine check | image FILE | install FOLDER FILE disk=GB | run FOLDER [KEY=VALUE...]");
    }
    objc_autoreleasePoolPop(pool);
    return 0;
}

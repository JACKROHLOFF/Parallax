// Which commands come into an application's View menu by themselves (Enter Full Screen, Show Tab Bar, Show All Tabs ...), when, and at which place? ./view-menu: puts itself into a bundle and starts itself once for every case.
// Said: the items of the View menu before it was opened for the first time, and after that.
#import <Cocoa/Cocoa.h>

@interface Doc : NSDocument
@end
static NSWindow *window(NSUInteger more);
@implementation Doc
- (void)makeWindowControllers { [self addWindowController:[[NSWindowController alloc] initWithWindow:window(NSWindowStyleMaskResizable)]]; }
- (NSData *)dataOfType:(NSString *)type error:(NSError **)e { return [NSData data]; }
- (BOOL)readFromData:(NSData *)d ofType:(NSString *)t error:(NSError **)e { return YES; }
@end

static NSMenu *menu(NSMenu *bar, NSString *title, NSArray *items) {
    NSMenu *m = [[NSMenu alloc] initWithTitle:title];
    for (NSArray *i in items) if (i.count) [m addItemWithTitle:i[0] action:NSSelectorFromString(i[1]) keyEquivalent:i[2]]; else [m addItem:[NSMenuItem separatorItem]];
    [bar addItemWithTitle:title action:NULL keyEquivalent:@""].submenu = m; return m;
}
static NSWindow *window(NSUInteger more) {
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 500, 400) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | more backing:NSBackingStoreBuffered defer:NO];
    w.title = @"A"; w.releasedWhenClosed = NO; return w;
}
static void wait_(double s) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow:s]; NSEvent *e; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
static void details(const char *when) {
    printf(" %s\n", when);
    for (NSMenuItem *top in NSApp.mainMenu.itemArray) {
        if ([top.title isEqual:@"Arrange"] || [top.title isEqual:@"Window"]) continue;
        printf("  \"%s\"\n", top.title.UTF8String);
        for (NSMenuItem *i in top.submenu.itemArray) {
            if (i.isSeparatorItem) { printf("    -\n"); continue; }
            printf("    \"%s\" %s key \"%s\" %lx%s%s%s id %s target %s picture %d\n", i.title.UTF8String, i.action ? sel_getName(i.action) : "none", [i.keyEquivalent stringByAddingPercentEncodingWithAllowedCharacters:NSCharacterSet.alphanumericCharacterSet].UTF8String, (unsigned long)i.keyEquivalentModifierMask,
                   i.isHidden ? " hidden" : "", i.isAlternate ? " alternate" : "", i.isEnabled ? "" : " off", i.identifier.UTF8String ?: "none", i.target ? object_getClassName(i.target) : "none", i.image != nil);
        }
    }
    fflush(stdout);
}
static void open_(NSMenu *m) {
    if (!m) return;
    NSTimer *t = [NSTimer timerWithTimeInterval:0.4 repeats:NO block:^(NSTimer *x) { [m cancelTracking]; }]; [NSRunLoop.currentRunLoop addTimer:t forMode:NSEventTrackingRunLoopMode];
    [m popUpMenuPositioningItem:nil atLocation:NSMakePoint(400, 400) inView:nil]; wait_(0.3);
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (!strstr(argv[0], ".app/")) {
            NSFileManager *f = NSFileManager.defaultManager;
            for (NSString *how in @[ @"other", @"empty", @"toolbar", @"toolbar and sidebar", @"full", @"sidebar only", @"line at the end", @"fixed size", @"no window", @"other name", @"no View menu", @"two", @"full elsewhere", @"primary", @"never full", @"no tabs", @"tabs wanted", @"documents", @"documents toolbar", @"documents full", @"documents without tabs", @"documents other name", @"full screen not wanted" ]) {
                if (argc > 1 && ![how isEqual:@(argv[1])]) continue;  // only one case
                BOOL documents = [how hasPrefix:@"documents"];
                NSString *app = [NSTemporaryDirectory() stringByAppendingPathComponent:documents ? @"ViewsD.app" : @"Views.app"], *in = [app stringByAppendingPathComponent:@"Contents/MacOS"];
                if (![f fileExistsAtPath:app]) {
                    [f createDirectoryAtPath:in withIntermediateDirectories:YES attributes:nil error:nil]; [f copyItemAtPath:NSBundle.mainBundle.executablePath ?: NSProcessInfo.processInfo.arguments[0] toPath:[in stringByAppendingPathComponent:@"Views"] error:nil];
                    NSMutableDictionary *info = [@{@"CFBundleExecutable" : @"Views", @"CFBundleIdentifier" : documents ? @"org.example.views-d" : @"org.example.views", @"CFBundleName" : @"Arrange", @"CFBundlePackageType" : @"APPL"} mutableCopy];
                    if (documents) info[@"CFBundleDocumentTypes"] = @[ @{@"CFBundleTypeName" : @"Text", @"CFBundleTypeRole" : @"Editor", @"NSDocumentClass" : @"Doc", @"CFBundleTypeExtensions" : @[ @"views" ]} ];
                    [info writeToFile:[app stringByAppendingPathComponent:@"Contents/Info.plist"] atomically:YES];
                }
                printf("== %s\n", how.UTF8String); fflush(stdout);
                NSString *said = [NSTemporaryDirectory() stringByAppendingPathComponent:@"views-said.txt"]; [f removeItemAtPath:said error:nil];
                NSTask *t = [[NSTask alloc] init]; t.launchPath = @"/usr/bin/open"; t.arguments = @[ @"-n", @"-W", @"-a", app, @"--stdout", said, @"--args", how ]; [t launch]; [t waitUntilExit];
                printf("%s", [[NSString stringWithContentsOfFile:said encoding:NSUTF8StringEncoding error:nil] ?: @"(said nothing)\n" UTF8String]); fflush(stdout);
            }
            return 0;
        }
        NSString *how = @(argv[1]);
        [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSMenu *bar = [[NSMenu alloc] initWithTitle:@""];
        menu(bar, @"Arrange", @[ @[ @"Quit Arrange", @"terminate:", @"q" ] ]);
        NSArray *bigger = @[ @"Bigger", @"bigger:", @"+" ], *tool = @[ @"Show Toolbar", @"toggleToolbarShown:", @"t" ], *custom = @[ @"Customize Toolbar…", @"runToolbarCustomizationPalette:", @"" ], *side = @[ @"Show Sidebar", @"toggleSidebar:", @"s" ], *full = @[ @"Enter Full Screen", @"toggleFullScreen:", @"f" ];
        NSString *name = [how hasSuffix:@"other name"] ? @"Ansicht" : @"View";
        if (![how isEqual:@"no View menu"])
            menu(bar, name, [how isEqual:@"empty"] ? @[] : [how hasSuffix:@"toolbar"] ? @[ tool, custom ] : [how isEqual:@"toolbar and sidebar"] ? @[ tool, custom, @[], side, bigger ] : [how isEqual:@"full"] || [how isEqual:@"documents full"] ? @[ bigger, full ] : [how isEqual:@"sidebar only"] ? @[ side ]
                 : [how isEqual:@"line at the end"] ? @[ bigger, @[] ] : [how hasSuffix:@"other name"] ? @[ tool, bigger ] : @[ bigger ]);
        if ([how isEqual:@"two"]) menu(bar, @"View", @[ tool ]);
        if ([how isEqual:@"full elsewhere"]) menu(bar, @"Things", @[ full ]);
        NSApp.windowsMenu = menu(bar, @"Window", @[ @[ @"Minimize", @"performMiniaturize:", @"m" ], @[ @"Zoom", @"performZoom:", @"" ], @[], @[ @"Bring All to Front", @"arrangeInFront:", @"" ] ]);
        if ([how isEqual:@"no tabs"] || [how isEqual:@"documents without tabs"]) NSWindow.allowsAutomaticWindowTabbing = NO;
        if ([how isEqual:@"full screen not wanted"]) [NSUserDefaults.standardUserDefaults registerDefaults:@{@"NSFullScreenMenuItemEverywhere" : @NO}];
        NSApp.mainMenu = bar;
        dispatch_async(dispatch_get_main_queue(), ^{ @autoreleasepool {
            [NSApp activateIgnoringOtherApps:YES]; wait_(0.7);
            if (![how hasPrefix:@"documents"] && ![how isEqual:@"no window"]) {
                NSWindow *a = window([how isEqual:@"fixed size"] ? 0 : NSWindowStyleMaskResizable);
                if ([how isEqual:@"primary"]) a.collectionBehavior = NSWindowCollectionBehaviorFullScreenPrimary;
                if ([how isEqual:@"never full"]) a.collectionBehavior = NSWindowCollectionBehaviorFullScreenNone;
                if ([how isEqual:@"tabs wanted"]) a.tabbingMode = NSWindowTabbingModePreferred;
                if ([how hasSuffix:@"toolbar"]) { NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"t"]; a.toolbar = t; }
                [a makeKeyAndOrderFront:nil]; wait_(0.5);
            }
            if ([how hasPrefix:@"documents"] && !NSApp.windows.count) { [NSDocumentController.sharedDocumentController newDocument:nil]; wait_(0.5); }
            printf(" windows %d, documents %d\n", (int)NSApp.windows.count, (int)NSDocumentController.sharedDocumentController.documents.count);
            details("before"); open_([NSApp.mainMenu itemWithTitle:name].submenu); details("opened");
            if ([how isEqual:@"two"]) { open_([NSApp.mainMenu itemAtIndex:2].submenu); details("the second one opened too"); }
            if ([how isEqual:@"no View menu"] || [how isEqual:@"documents"]) { open_(NSApp.windowsMenu); details("the Window menu opened too"); }
            fflush(stdout); exit(0);
        } });
        [NSApp run];
    }
    return 0;
}

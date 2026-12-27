// What does AppKit put into the menus of a real app (one in a bundle, launched like any other) by itself? ./menus-of-an-app none: the program never makes a menu. "bar": an App, Edit, View and Window menu, set as the app's
// main menu, with NSApp.windowsMenu, and a window that can be resized. The program puts itself into a bundle first. Said for every item: depth, title, action, keys, on or off, hidden, alternate.
#import <Cocoa/Cocoa.h>

static void say(NSMenu *menu, int depth) {
    for (NSMenuItem *i in menu.itemArray) {
        if (i.separatorItem) { printf("%*s-%s\n", 2 * depth, "", i.hidden ? " hidden" : ""); continue; }
        printf("%*s\"%s\" %s key \"%s\" %lx %s%s%s\n", 2 * depth, "", i.title.UTF8String, i.action ? sel_getName(i.action) : "no action",
               [[i.keyEquivalent stringByAddingPercentEncodingWithAllowedCharacters:NSCharacterSet.alphanumericCharacterSet] UTF8String], (unsigned long)i.keyEquivalentModifierMask, i.enabled ? "on" : "off", i.hidden ? " hidden" : "", i.alternate ? " alternate" : "");
        if (i.submenu) say(i.submenu, depth + 1);
    }
}
static void all(NSMenu *m) { [m update]; for (NSMenuItem *i in m.itemArray) if (i.submenu) all(i.submenu); }
static NSMenu *menu(NSMenu *bar, NSString *title, NSArray *items) {
    NSMenu *m = [[NSMenu alloc] initWithTitle:title];
    for (NSArray *i in items) [m addItemWithTitle:i[0] action:NSSelectorFromString(i[1]) keyEquivalent:i[2]];
    [bar addItemWithTitle:title action:NULL keyEquivalent:@""].submenu = m; return m;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc > 1 && argv[1][0] != '-' && !strstr(argv[0], ".app/")) {
            NSFileManager *f = NSFileManager.defaultManager; NSString *me = NSProcessInfo.processInfo.arguments[0], *app = [NSTemporaryDirectory() stringByAppendingPathComponent:@"Plain.app"], *in = [app stringByAppendingPathComponent:@"Contents/MacOS"];
            [f removeItemAtPath:app error:nil]; [f createDirectoryAtPath:in withIntermediateDirectories:YES attributes:nil error:nil]; [f copyItemAtPath:NSBundle.mainBundle.executablePath ?: me toPath:[in stringByAppendingPathComponent:@"Plain"] error:nil];
            [@{@"CFBundleExecutable" : @"Plain", @"CFBundleIdentifier" : @"org.example.plain", @"CFBundleName" : @"Plain", @"CFBundlePackageType" : @"APPL"} writeToFile:[app stringByAppendingPathComponent:@"Contents/Info.plist"] atomically:YES];
            for (NSString *how in @[ @"none", @"bar" ]) {
                printf("== %s\n", how.UTF8String); fflush(stdout);
                NSTask *t = [[NSTask alloc] init]; t.launchPath = [in stringByAppendingPathComponent:@"Plain"]; t.arguments = @[ how ]; [t launch]; [t waitUntilExit];
            }
            return 0;
        }
        [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        if (argc > 1 && !strcmp(argv[1], "bar")) {
            NSMenu *bar = [[NSMenu alloc] initWithTitle:@""];
            menu(bar, @"Plain", @[ @[ @"About Plain", @"orderFrontStandardAboutPanel:", @"" ], @[ @"Quit Plain", @"terminate:", @"q" ] ]);
            menu(bar, @"Edit", @[ @[ @"Undo", @"undo:", @"z" ], @[ @"Cut", @"cut:", @"x" ], @[ @"Copy", @"copy:", @"c" ], @[ @"Paste", @"paste:", @"v" ] ]);
            menu(bar, @"View", @[ @[ @"Bigger", @"bigger:", @"+" ] ]);
            NSMenu *w = menu(bar, @"Window", @[ @[ @"Minimize", @"performMiniaturize:", @"m" ], @[ @"Zoom", @"performZoom:", @"" ] ]);
            NSApp.mainMenu = bar; NSApp.windowsMenu = w;
        }
        NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 500, 400) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO];
        w.title = @"First"; w.releasedWhenClosed = NO; [w makeKeyAndOrderFront:nil];
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
            printf("a main menu: %s\n", NSApp.mainMenu ? "yes" : "no"); printf("a windows menu: %s\n", NSApp.windowsMenu.title.UTF8String ?: "no"); all(NSApp.mainMenu); say(NSApp.mainMenu, 0); fflush(stdout); exit(0);
        });
        [NSApp activateIgnoringOtherApps:YES]; [NSApp run];
    }
    return 0;
}

// When do the window commands come into an application's Window and View menus (Fill, Center, Move & Resize, tabs ...), and where does each put the windows? ./window-arranging: puts itself into a bundle and starts itself once for every case.
// Said: the number of items in the menus at several moments, and the frames of three windows before and after each command, as distances from the four sides of the screen's visible area.
#import <Cocoa/Cocoa.h>

static NSMenu *menu(NSMenu *bar, NSString *title, NSArray *items) {
    NSMenu *m = [[NSMenu alloc] initWithTitle:title];
    for (NSArray *i in items) [m addItemWithTitle:i[0] action:NSSelectorFromString(i[1]) keyEquivalent:i[2]];
    [bar addItemWithTitle:title action:NULL keyEquivalent:@""].submenu = m; return m;
}
static int count(NSMenu *m) { int n = 0; for (NSMenuItem *i in m.itemArray) if (!i.separatorItem) n += 1 + (i.submenu ? count(i.submenu) : 0); return n; }
static void names(NSMenu *m, NSMutableArray *to) { for (NSMenuItem *i in m.itemArray) { if (i.separatorItem) { [to addObject:@"-"]; continue; } [to addObject:[NSString stringWithFormat:@"%@%@%@", i.title, i.enabled ? @"" : @" (off)", i.hidden ? @" (hidden)" : @""]]; if (i.submenu) { [to addObject:@"<"]; names(i.submenu, to); [to addObject:@">"]; } } }
static void tell(const char *when) {
    printf("%s:", when);
    for (NSMenuItem *i in NSApp.mainMenu.itemArray) printf(" %s %d", i.title.UTF8String, count(i.submenu));
    printf("\n"); fflush(stdout);
}
static void whole(NSString *title) { NSMenu *m = [NSApp.mainMenu itemWithTitle:title].submenu; NSMutableArray *a = [NSMutableArray array]; names(m, a); printf("%s menu: %s\n", title.UTF8String, [a componentsJoinedByString:@" | "].UTF8String); fflush(stdout); }
static NSMutableArray *windows;
static NSWindow *window(NSString *title, NSRect r, NSUInteger more) {
    NSWindow *w = [[NSWindow alloc] initWithContentRect:r styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | more backing:NSBackingStoreBuffered defer:NO];
    w.title = title; w.releasedWhenClosed = NO; [windows addObject:w]; return w;
}
static void wait_(double s) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow:s]; NSEvent *e; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; }
static void frames(const char *after) {
    NSRect v = NSScreen.mainScreen.visibleFrame; printf("  %-22s", after);
    for (NSWindow *w in windows) { NSRect f = w.frame; printf(" %s [left %g bottom %g right %g top %g]%s%s", w.title.UTF8String, f.origin.x - v.origin.x, f.origin.y - v.origin.y, NSMaxX(v) - NSMaxX(f), NSMaxY(v) - NSMaxY(f), w.isZoomed ? " zoomed" : "", w.isKeyWindow ? " key" : ""); }
    printf("\n"); fflush(stdout);
}
static void details(NSMenu *m, int depth) {
    for (NSMenuItem *i in m.itemArray) {
        printf("%*s", depth * 2, ""); if (i.isSeparatorItem) { printf("-\n"); continue; }
        printf("\"%s\" %s key \"%s\" %lx%s%s%s id %s target %s picture %d tag %ld\n", i.title.UTF8String, i.action ? sel_getName(i.action) : "none", [i.keyEquivalent stringByAddingPercentEncodingWithAllowedCharacters:NSCharacterSet.alphanumericCharacterSet].UTF8String, (unsigned long)i.keyEquivalentModifierMask,
               i.isHidden ? " hidden" : "", i.isAlternate ? " alternate" : "", i.isEnabled ? "" : " off", i.identifier.UTF8String ?: "none", i.target ? object_getClassName(i.target) : "none", i.image != nil, (long)i.tag);
        if (i.submenu) details(i.submenu, depth + 1);
    }
}
static NSMenuItem *find(NSMenu *m, SEL s) { for (NSMenuItem *i in m.itemArray) { if (i.action == s) return i; NSMenuItem *x = i.submenu ? find(i.submenu, s) : nil; if (x) return x; } return nil; }
static BOOL press(const char *name) {
    [NSApp.mainMenu update]; NSMenuItem *i = find(NSApp.mainMenu, sel_registerName(name)); if (!i) { printf("  %s: no such item\n", name); return NO; }
    [i.menu update]; if (!i.enabled) { printf("  %s: off\n", name); return NO; }
    [i.menu performActionForItemAtIndex:[i.menu indexOfItem:i]]; wait_(0.9); return YES;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (!strstr(argv[0], ".app/")) {
            NSFileManager *f = NSFileManager.defaultManager; NSString *app = [NSTemporaryDirectory() stringByAppendingPathComponent:@"Arrange.app"], *in = [app stringByAppendingPathComponent:@"Contents/MacOS"];
            [f removeItemAtPath:app error:nil]; [f createDirectoryAtPath:in withIntermediateDirectories:YES attributes:nil error:nil]; [f copyItemAtPath:NSBundle.mainBundle.executablePath ?: NSProcessInfo.processInfo.arguments[0] toPath:[in stringByAppendingPathComponent:@"Arrange"] error:nil];
            [@{@"CFBundleExecutable" : @"Arrange", @"CFBundleIdentifier" : @"org.example.arrange", @"CFBundleName" : @"Arrange", @"CFBundlePackageType" : @"APPL"} writeToFile:[app stringByAppendingPathComponent:@"Contents/Info.plist"] atomically:YES];
            for (NSString *how in @[ @"resizable", @"fixed size", @"panel", @"no window", @"menu not named", @"no menu for windows", @"no tabs", @"only front", @"only zoom", @"other items", @"usual", @"usual, set later", @"when", @"arrange" ]) {
                if (argc > 1 && ![how isEqual:@(argv[1])]) continue;  // only one case
                printf("== %s\n", how.UTF8String); fflush(stdout);
                NSString *said = [NSTemporaryDirectory() stringByAppendingPathComponent:@"arrange-said.txt"]; [f removeItemAtPath:said error:nil];
                NSTask *t = [[NSTask alloc] init]; t.launchPath = @"/usr/bin/open"; t.arguments = @[ @"-n", @"-W", @"-a", app, @"--stdout", said, @"--args", how ]; [t launch]; [t waitUntilExit];  // through the Finder's door: started otherwise, an app doesn't come to the front any more
                printf("%s", [[NSString stringWithContentsOfFile:said encoding:NSUTF8StringEncoding error:nil] ?: @"(said nothing)\n" UTF8String]); fflush(stdout);
            }
            return 0;
        }
        NSString *how = @(argv[1]); windows = [NSMutableArray new];
        [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSMenu *bar = [[NSMenu alloc] initWithTitle:@""];
        menu(bar, @"Arrange", @[ @[ @"Quit Arrange", @"terminate:", @"q" ] ]);
        menu(bar, @"View", @[ @[ @"Bigger", @"bigger:", @"+" ] ]);
        if (![how isEqual:@"no menu for windows"]) {
            NSArray *plain = @[ @[ @"Minimize", @"performMiniaturize:", @"m" ], @[ @"Zoom", @"performZoom:", @"" ], @[ @"Own", @"own:", @"" ], @[ @"Bring All to Front", @"arrangeInFront:", @"" ] ];
            NSMenu *w = menu(bar, @"Window", [how hasPrefix:@"usual"] ? @[ plain[0], plain[1], plain[3] ] : [how isEqual:@"only front"] ? @[ plain[3] ] : [how isEqual:@"only zoom"] ? @[ plain[2], plain[1] ] : [how isEqual:@"other items"] ? @[ plain[2] ] : plain);
            if ([how hasPrefix:@"usual"]) [w insertItem:[NSMenuItem separatorItem] atIndex:2];
            if (![how isEqual:@"menu not named"]) NSApp.windowsMenu = w;
        }
        if ([how isEqual:@"no tabs"]) NSWindow.allowsAutomaticWindowTabbing = NO;
        NSApp.mainMenu = bar; tell("before launching");
        dispatch_async(dispatch_get_main_queue(), ^{ @autoreleasepool {
        tell("launched"); [NSApp activateIgnoringOtherApps:YES]; wait_(0.7); tell("active");
        if (![how isEqual:@"no window"]) {
            NSWindow *a;
            if ([how isEqual:@"panel"]) { a = [[NSPanel alloc] initWithContentRect:NSMakeRect(200, 200, 500, 400) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO]; a.title = @"A"; [windows addObject:a]; }
            else a = window(@"A", NSMakeRect(200, 200, 500, 400), [how isEqual:@"fixed size"] ? 0 : NSWindowStyleMaskResizable);
            [a makeKeyAndOrderFront:nil]; tell("window ordered front"); wait_(0.7); tell("a moment later");
        }
        [NSApp.mainMenu update]; tell("menus updated"); wait_(0.3); tell("and later");
        whole(@"Window"); whole(@"View");
        if (![how isEqual:@"when"] && ![how isEqual:@"arrange"]) {  // opened, and what is in it then
            NSMenu *w = [NSApp.mainMenu itemWithTitle:@"Window"].submenu;
            if (w) {
                NSTimer *t = [NSTimer timerWithTimeInterval:0.4 repeats:NO block:^(NSTimer *x) { [w cancelTracking]; }]; [NSRunLoop.currentRunLoop addTimer:t forMode:NSEventTrackingRunLoopMode];
                [w popUpMenuPositioningItem:nil atLocation:NSMakePoint(400, 400) inView:nil]; wait_(0.3); printf("opened: "); whole(@"Window"); whole(@"View");
                if ([how isEqual:@"resizable"]) details(w, 1);
            }
        }
        if ([how isEqual:@"when"]) {
            NSMenu *w = NSApp.windowsMenu;
            for (int k = 0; k < 4; k++) { wait_(1); char t[60]; snprintf(t, sizeof t, "after %d s more", k + 1); tell(t); }
            [w update]; tell("Window menu updated"); wait_(0.2); tell("  and later");
            [NSNotificationCenter.defaultCenter postNotificationName:NSMenuDidBeginTrackingNotification object:NSApp.mainMenu]; wait_(0.2); tell("said that a menu is being used");
            NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:NSEventModifierFlagCommand timestamp:0 windowNumber:[windows[0] windowNumber] context:nil characters:@"j" charactersIgnoringModifiers:@"j" isARepeat:NO keyCode:38];
            [NSApp.mainMenu performKeyEquivalent:e]; wait_(0.2); tell("a key that nobody has");
            [NSApp postEvent:e atStart:NO]; wait_(0.3); tell("the same as an event");
            NSWindow *b = window(@"B", NSMakeRect(300, 260, 520, 380), NSWindowStyleMaskResizable); [b makeKeyAndOrderFront:nil]; wait_(0.5); tell("a second window");
            [b orderOut:nil]; wait_(0.3); tell("closed again");
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 600000000), dispatch_get_main_queue(), ^{ [w cancelTracking]; });
            [[NSRunLoop currentRunLoop] performBlock:^{ tell("while the menu is open"); }]; 
            NSTimer *t = [NSTimer timerWithTimeInterval:0.4 repeats:NO block:^(NSTimer *x) { tell("the menu is open"); whole(@"Window"); [w cancelTracking]; }]; [NSRunLoop.currentRunLoop addTimer:t forMode:NSEventTrackingRunLoopMode];
            [w popUpMenuPositioningItem:nil atLocation:NSMakePoint(400, 400) inView:nil]; tell("opened as a menu of its own"); wait_(0.3); tell("  and later");
            whole(@"Window"); whole(@"View");
        }
        if ([how isEqual:@"arrange"]) {
            // the commands come when the menu is opened for the first time
            NSTimer *t = [NSTimer timerWithTimeInterval:0.4 repeats:NO block:^(NSTimer *x) { [NSApp.windowsMenu cancelTracking]; }]; [NSRunLoop.currentRunLoop addTimer:t forMode:NSEventTrackingRunLoopMode];
            [NSApp.windowsMenu popUpMenuPositioningItem:nil atLocation:NSMakePoint(400, 400) inView:nil]; wait_(0.3); tell("the Window menu has been open");
            NSRect s = NSScreen.mainScreen.frame, v = NSScreen.mainScreen.visibleFrame; printf("screen %g %g, visible %g %g %g %g\n", s.size.width, s.size.height, v.origin.x, v.origin.y, v.size.width, v.size.height);
            NSRect start[3] = { NSMakeRect(200, 200, 500, 400), NSMakeRect(300, 260, 520, 380), NSMakeRect(340, 320, 420, 300) };
            for (int k = 1; k < 3; k++) [window(k == 1 ? @"B" : @"C", start[k], NSWindowStyleMaskResizable) orderFront:nil];
            NSMutableArray *old = [NSMutableArray array]; for (int k = 0; k < 3; k++) { [windows[k] setFrame:NSMakeRect(start[k].origin.x, start[k].origin.y, start[k].size.width, start[k].size.height) display:YES]; }
            const char *all[] = { "_zoomFill:", "_zoomCenter:", "_zoomLeft:", "_zoomRight:", "_zoomTop:", "_zoomBottom:", "_zoomTopLeft:", "_zoomTopRight:", "_zoomBottomLeft:", "_zoomBottomRight:", "_zoomLeftAndRight:", "_zoomLeftThreeUp:", "_zoomRightAndLeft:", "_zoomRightThreeUp:", "_zoomTopAndBottom:", "_zoomTopThreeUp:", "_zoomBottomAndTop:", "_zoomBottomThreeUp:", "_zoomQuarters:", "performZoom:", "zoomAll:", "arrangeInFront:" };
            for (int n = 0; n < sizeof all / sizeof *all; n++) {
                for (int k = 0; k < 3; k++) [windows[k] setFrame:start[k] display:YES];
                [windows[2] orderFront:nil]; [windows[1] orderFront:nil]; [windows[0] makeKeyAndOrderFront:nil]; wait_(0.3);
                if (!n) frames("at first");
                if (!press(all[n])) continue;
                frames(all[n]);
                if (n < 19) { if (press("_zoomUntile:")) frames("  back"); }
            }
            for (int k = 0; k < 3; k++) [windows[k] setFrame:start[k] display:YES];
            [windows[0] makeKeyAndOrderFront:nil]; wait_(0.3); press("_zoomLeft:"); press("_zoomTop:"); frames("left, then top"); press("_zoomUntile:"); frames("  back"); press("_zoomUntile:"); frames("  back again");
            press("_zoomFill:"); press("_zoomFill:"); frames("fill twice"); press("_zoomUntile:"); frames("  back");
            press("_zoomLeft:"); [windows[0] setFrameOrigin:NSMakePoint(100, 300)]; wait_(0.3); frames("left, then moved"); press("_zoomUntile:"); frames("  back");
            [windows[0] setContentMinSize:NSMakeSize(900, 300)]; press("_zoomLeft:"); frames("left, at least 900 wide"); press("_zoomRight:"); frames("right, at least 900 wide");
            [windows[1] orderOut:nil]; [windows[2] orderOut:nil]; [windows[0] setContentMinSize:NSZeroSize]; [windows[0] setFrame:start[0] display:YES]; press("_zoomLeftAndRight:"); frames("left & right, alone"); press("_zoomUntile:"); press("_zoomQuarters:"); frames("quarters, alone");
            whole(@"Window");
        }
        exit(0);
        } });
        [NSApp run];  // the commands come only into a program that runs like this, not into one that fetches its events by itself
    }
    return 0;
}

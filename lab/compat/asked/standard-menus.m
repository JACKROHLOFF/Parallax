// What does AppKit itself put into an app's menus? The recordings of 25 apps on macOS 27.3.1 have 30 to 50 items more than the same apps in Darling
// (notational-velocity 110 and 60, sky 103 and 66). An ordinary menu bar made by the program: App, File, Edit, View, Window and Help, with a window
// that can be resized and has a text view. Said for every item: depth, title, action, keys, on or off, hidden, alternate, tag, picture.
#import <Cocoa/Cocoa.h>

static void say(NSMenu *menu, int depth) {
    for (NSMenuItem *i in menu.itemArray) {
        if (i.separatorItem) { printf("%*s-%s\n", 2 * depth, "", i.hidden ? " hidden" : ""); continue; }
        printf("%*s\"%s\" %s key \"%s\" %lx %s%s%s tag %ld target %s picture %s id %s\n", 2 * depth, "", i.title.UTF8String, i.action ? sel_getName(i.action) : "no action",
               [[i.keyEquivalent stringByAddingPercentEncodingWithAllowedCharacters:NSCharacterSet.alphanumericCharacterSet] UTF8String], (unsigned long)i.keyEquivalentModifierMask,
               i.enabled ? "on" : "off", i.hidden ? " hidden" : "", i.alternate ? " alternate" : "", (long)i.tag, i.target ? object_getClassName(i.target) : "nil",
               i.image ? (i.image.accessibilityDescription ?: i.image.name ?: @"yes").UTF8String : "no", i.identifier.UTF8String ?: "none");
        if (i.submenu) say(i.submenu, depth + 1);
    }
}

static NSMenu *menu(NSMenu *bar, NSString *title, NSArray *items) {
    NSMenu *m = [[NSMenu alloc] initWithTitle:title];
    for (NSArray *i in items) [m addItemWithTitle:i[0] action:NSSelectorFromString(i[1]) keyEquivalent:i[2]];
    NSMenuItem *holder = [bar addItemWithTitle:title action:NULL keyEquivalent:@""];
    holder.submenu = m;
    return m;
}

static void all(NSMenu *m) { [m update]; for (NSMenuItem *i in m.itemArray) if (i.submenu) all(i.submenu); }

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSMenu *bar = [NSMenu new];
        menu(bar, @"App", @[@[@"About App", @"orderFrontStandardAboutPanel:", @""], @[@"Quit App", @"terminate:", @"q"]]);
        menu(bar, @"File", @[@[@"New", @"newDocument:", @"n"], @[@"Close", @"performClose:", @"w"]]);
        menu(bar, @"Edit", @[@[@"Undo", @"undo:", @"z"], @[@"Cut", @"cut:", @"x"], @[@"Copy", @"copy:", @"c"], @[@"Paste", @"paste:", @"v"], @[@"Select All", @"selectAll:", @"a"]]);
        menu(bar, @"View", @[@[@"Show Toolbar", @"toggleToolbarShown:", @"t"]]);
        NSMenu *windows = menu(bar, @"Window", @[@[@"Minimize", @"performMiniaturize:", @"m"], @[@"Zoom", @"performZoom:", @""], @[@"Bring All to Front", @"arrangeInFront:", @""]]);
        NSMenu *help = menu(bar, @"Help", @[@[@"App Help", @"showHelp:", @"?"]]);
        NSApp.mainMenu = bar; NSApp.windowsMenu = windows; NSApp.helpMenu = help;
        [NSApp finishLaunching];
        printf("== launched, no window\n"); say(bar, 0);
        NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 500, 300) styleMask:15 backing:NSBackingStoreBuffered defer:NO];
        w.title = @"First"; w.contentView = [[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 500, 300)];
        [w makeKeyAndOrderFront:nil]; [NSApp activateIgnoringOtherApps:YES];
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
            all(bar); printf("== a window with a text view\n"); say(bar, 0);
            NSText *t = (NSText *)w.contentView; t.string = @"some words"; [t selectAll:nil];
            all(bar); printf("== words are selected\n"); say(bar, 0);
            fflush(stdout); exit(0);
        });
        [NSApp run];
    }
    return 0;
}

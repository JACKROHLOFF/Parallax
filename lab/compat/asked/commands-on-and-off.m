// Which commands of the application and of a window are on, by the kind of window; what an item without an identifier of its own says; how the limits of a window and of its content go together.
#import <Cocoa/Cocoa.h>
static NSMenuItem *it(NSString *t, NSString *a) { return [[NSMenuItem alloc] initWithTitle:t action:a ? NSSelectorFromString(a) : NULL keyEquivalent:@""]; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    printf("NSApplication validateMenuItem: %d validateUserInterfaceItem: %d\n", [NSApp respondsToSelector:@selector(validateMenuItem:)], [NSApp respondsToSelector:@selector(validateUserInterfaceItem:)]);
    for (NSString *a in @[ @"zoomAll:", @"miniaturizeAll:", @"closeAll:", @"arrangeInFront:", @"alternateArrangeInFront:", @"startDictation:", @"orderFrontCharacterPalette:", @"hide:", @"terminate:", @"orderFrontStandardAboutPanel:", @"hideOtherApplications:", @"unhideAllApplications:", @"runPageLayout:", @"orderFrontColorPanel:", @"showHelp:" ]) {
        NSMenuItem *i = it(@"x", a); printf("  %s: menu %d, item %d\n", a.UTF8String, [NSApp respondsToSelector:@selector(validateMenuItem:)] ? [NSApp validateMenuItem:i] : -1, [NSApp validateUserInterfaceItem:i]);
    }
    NSMenuItem *i = it(@"Copy", @"copy:"); printf("identifier of copy: %s", i.identifier.UTF8String); i.action = @selector(paste:); printf(", after another action %s", i.identifier.UTF8String); i.identifier = @"own"; printf(", own %s", i.identifier.UTF8String); i.identifier = nil; printf(", nil again %s\n", i.identifier.UTF8String);
    i = it(@"Plain", nil); printf("no action: %s\n", i.identifier.UTF8String); i.submenu = [[NSMenu alloc] initWithTitle:@"s"]; printf("with a submenu: %s, action %s\n", i.identifier.UTF8String, i.action ? sel_getName(i.action) : "none");
    i = it(@"Copy", @"copy:"); i.submenu = [[NSMenu alloc] initWithTitle:@"s"]; printf("copy: with a submenu: %s, action %s\n", i.identifier.UTF8String, i.action ? sel_getName(i.action) : "none"); printf("separator: %s\n", [[NSMenuItem separatorItem] identifier].UTF8String);
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:YES];
    w.contentMinSize = NSMakeSize(250, 150); w.contentMaxSize = NSMakeSize(500, 400); printf("min %s max %s\n", NSStringFromSize(w.minSize).UTF8String, NSStringFromSize(w.maxSize).UTF8String);
    w.minSize = NSMakeSize(260, 190); w.maxSize = NSMakeSize(510, 440); printf("content min %s max %s\n", NSStringFromSize(w.contentMinSize).UTF8String, NSStringFromSize(w.contentMaxSize).UTF8String);
    for (NSString *a in @[ @"performClose:", @"performMiniaturize:", @"performZoom:", @"zoom:", @"miniaturize:", @"toggleFullScreen:", @"toggleToolbarShown:", @"runToolbarCustomizationPalette:", @"toggleTabBar:", @"toggleTabOverview:", @"selectNextTab:", @"mergeAllWindows:", @"moveTabToNewWindow:", @"_zoomFill:", @"_zoomCenter:", @"_zoomLeft:", @"_zoomUntile:", @"_tileLeft:", @"print:", @"saveFrameUsingName:", @"makeKeyAndOrderFront:", @"nothing:" ]) {
        printf("  window %s:", a.UTF8String);
        for (NSNumber *m in @[ @1, @3, @5, @9, @15, @0 ]) {
            NSWindow *v = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:m.intValue backing:NSBackingStoreBuffered defer:YES]; NSMenuItem *x = it(@"x", a);
            printf(" mask %d: %d%s", m.intValue, [v validateMenuItem:x], [x.title isEqual:@"x"] ? "" : [NSString stringWithFormat:@" \"%@\"", x.title].UTF8String);
        }
        printf("\n");
    }
    NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"t"]; w.toolbar = t; NSMenuItem *x = it(@"x", @"toggleToolbarShown:"); printf("toolbar: %d %s", [w validateMenuItem:x], x.title.UTF8String); t.visible = NO; printf(", hidden: %d %s", [w validateMenuItem:x], x.title.UTF8String); w.toolbar = nil; printf(", none: %d %s\n", [w validateMenuItem:x], x.title.UTF8String);
} return 0; }

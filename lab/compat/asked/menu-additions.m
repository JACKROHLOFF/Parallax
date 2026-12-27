// Which items does AppKit put into an application's menus by itself, and what in a menu makes it do so? Every case is a program of its own: menu-additions CASE
#import <AppKit/AppKit.h>
static void tell(NSMenu *menu, int depth) {
    for (NSMenuItem *i in menu.itemArray) {
        printf("%*s", depth * 2 + 2, "");
        if (i.isSeparatorItem) { printf("-\n"); continue; }
        NSString *key = [i.keyEquivalent stringByAddingPercentEncodingWithAllowedCharacters:NSCharacterSet.alphanumericCharacterSet];
        printf("\"%s\" %s key \"%s\" %lx%s%s\n", i.title.UTF8String, i.action ? sel_getName(i.action) : "none", key.UTF8String, (unsigned long)i.keyEquivalentModifierMask, i.isHidden ? " hidden" : "", i.isAlternate ? " alternate" : "");
        if (i.submenu) tell(i.submenu, depth + 1);
    }
}
static NSMenu *add(NSMenu *bar, NSString *title, NSArray *items) {
    NSMenuItem *over = [bar addItemWithTitle:title action:NULL keyEquivalent:@""]; NSMenu *m = [[NSMenu alloc] initWithTitle:title]; over.submenu = m;
    for (NSString *x in items) { NSArray *p = [x componentsSeparatedByString:@"|"]; if (p.count < 2) [m addItem:NSMenuItem.separatorItem]; else [m addItemWithTitle:p[0] action:NSSelectorFromString(p[1]) keyEquivalent:p.count > 2 ? p[2] : @""]; }
    return m;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        NSString *c = argc > 1 ? @(argv[1]) : @"";
        [NSApplication sharedApplication]; [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
        NSMenu *bar = [[NSMenu alloc] initWithTitle:@"bar"], *w = nil;
        add(bar, @"App", [c isEqual:@"settings"] ? @[@"Preferences…|showPrefs:|,", @"Preferences...|a:", @"Preferences|b:", @"App Preferences…|c:", @"Preferences…|d:", @"PREFERENCES…|e:", @"Preferences …|f:"] : [c isEqual:@"services"] ? @[@"About App|orderFrontStandardAboutPanel:", @"Quit App|terminate:|q"] : @[@"Quit App|terminate:|q"]);
        if ([c hasPrefix:@"app "]) { [bar removeAllItems]; add(bar, @"App", [[c substringFromIndex:4] componentsSeparatedByString:@"+"]); }
        if ([c hasPrefix:@"menus "]) for (NSString *x in [[c substringFromIndex:6] componentsSeparatedByString:@"/"]) { NSArray *q = [x componentsSeparatedByString:@"="]; add(bar, q[0], [q[1] componentsSeparatedByString:@"+"]); }
        if ([c isEqual:@"settings"]) add(bar, @"Second", @[@"Preferences…|showPrefs:|,"]);
        if ([c isEqual:@"undo only"]) add(bar, @"Edit", @[@"Undo|undo:|z"]);
        if ([c isEqual:@"empty edit"]) add(bar, @"Edit", @[]);
        if ([c isEqual:@"other name"]) add(bar, @"Bearbeiten", @[@"Kopieren|copy:|c", @"Einsetzen|paste:|v"]);
        if ([c isEqual:@"copy only"]) add(bar, @"Things", @[@"Copy|copy:|c"]);
        if ([c isEqual:@"paste only"]) add(bar, @"Things", @[@"Paste|paste:|v"]);
        if ([c isEqual:@"cut only"]) add(bar, @"Things", @[@"Cut|cut:|x"]);
        if ([c isEqual:@"select only"]) add(bar, @"Things", @[@"Select All|selectAll:|a"]);
        if ([c isEqual:@"delete only"]) add(bar, @"Things", @[@"Delete|delete:"]);
        if ([c isEqual:@"two"]) { add(bar, @"One", @[@"Copy|copy:|c", @"Paste|paste:|v"]); add(bar, @"Edit", @[@"Undo|undo:|z", @"Copy|copy:|c", @"Paste|paste:|v"]); }
        if ([c isEqual:@"has palette"]) add(bar, @"Edit", @[@"Copy|copy:|c", @"Special Characters…|orderFrontCharacterPalette:"]);
        if ([c isEqual:@"has dictation"]) add(bar, @"Edit", @[@"Copy|copy:|c", @"Dictate|startDictation:"]);
        if ([c isEqual:@"ends with line"]) add(bar, @"Edit", @[@"Copy|copy:|c", @"-"]);
        if ([c isEqual:@"files"]) add(bar, @"File", @[@"Close|performClose:|w", @"Save|saveDocument:|s"]);
        if ([c isEqual:@"files other"]) add(bar, @"File", @[@"Close Window|performClose:|w", @"Close All|closeEverything:"]);
        if ([c isEqual:@"files no key"]) add(bar, @"File", @[@"Close|performClose:"]);
        if ([c isEqual:@"files other key"]) add(bar, @"File", @[@"Close|performClose:|W", @"X|x:|w"]);
        if ([c isEqual:@"files has"]) add(bar, @"File", @[@"Close|performClose:|w", @"Close All|closeAll:"]);
        if ([c isEqual:@"documents"]) add(bar, @"File", @[@"New|newDocument:|n", @"Open…|openDocument:|o", @"Close|performClose:|w", @"Save…|saveDocument:|s", @"Save As…|saveDocumentAs:|S", @"Revert to Saved|revertDocumentToSaved:", @"-", @"Page Setup…|runPageLayout:|P", @"Print…|printDocument:|p"]);
        if ([c hasPrefix:@"window"]) { w = add(bar, @"Window", [c isEqual:@"window empty"] ? @[] : [c isEqual:@"window zoom only"] ? @[@"Zoom|performZoom:"] : [c isEqual:@"window front only"] ? @[@"Bring All to Front|arrangeInFront:"] : @[@"Minimize|performMiniaturize:|m", @"Zoom|performZoom:", @"-", @"Bring All to Front|arrangeInFront:"]); if (![c isEqual:@"window not named"]) NSApp.windowsMenu = w; }
        if ([c isEqual:@"view"]) add(bar, @"View", @[@"Show Toolbar|toggleToolbarShown:|t"]);
        if ([c isEqual:@"view full"]) add(bar, @"View", @[@"Enter Full Screen|toggleFullScreen:|f"]);
        if ([c isEqual:@"view empty"]) add(bar, @"View", @[]);
        if ([c isEqual:@"view other"]) add(bar, @"View", @[@"Bigger|bigger:"]);
        if ([c isEqual:@"help"]) { NSMenu *h = add(bar, @"Help", @[@"App Help|showHelp:|?"]); NSApp.helpMenu = h; }
        NSApp.mainMenu = bar;
        printf("== %s\n", c.UTF8String);
        if (getenv("LATER")) NSApp.mainMenu = nil;
        [NSApp finishLaunching];
        if (getenv("LATER")) { [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.2]]; NSApp.mainMenu = bar; if (getenv("NOW")) for (NSMenuItem *i in bar.itemArray) printf("at once: %s %ld\n", i.title.UTF8String, (long)i.submenu.numberOfItems); }
        NSDate *end = [NSDate dateWithTimeIntervalSinceNow:0.4]; NSEvent *e;
        while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e];
        for (NSMenuItem *i in bar.itemArray) { if (![i.title isEqual:@"App"] || [c isEqual:@"settings"] || [c hasPrefix:@"app "]) { printf("\"%s\"\n", i.title.UTF8String); tell(i.submenu, 0); } }
        for (NSMenuItem *i in bar.itemArray) { NSUInteger n = i.submenu.numberOfItems; [i.submenu update]; if (i.submenu.numberOfItems != n) { printf("after update \"%s\"\n", i.title.UTF8String); tell(i.submenu, 0); } }
    }
    return 0;
}

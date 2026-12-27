// Where everything lies in macOS's own panels, and what their lists hold: spelling, substitutions, colours (five pickers, four sliders, renaming), fonts, typography, About, page setup, toolbar customization.
// One line for each view: PANEL <tab> depth <tab> class <tab> kind 'words' <tab> x y width height (from the upper left corner of the window's content) <tab> font size, state, action.
// Build: xcrun clang -w -framework AppKit panel-places.m      In both ages (also stamped with the SDK of macOS 15). It touches nothing: no setting, no file, no click by event; it ends by itself after about 20 seconds.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdio.h>

static NSString *plain(NSString *s) { return s ? [[s componentsSeparatedByCharactersInSet: NSCharacterSet.newlineCharacterSet] componentsJoinedByString: @" / "] : @""; }
static void rest(double s) { [NSRunLoop.currentRunLoop runUntilDate: [NSDate dateWithTimeIntervalSinceNow: s]]; }

static void walk(const char *panel, NSView *v, int depth) {
    NSString *words = @"", *kind = @"view"; NSMutableString *more = [NSMutableString string]; id c = v; NSView *content = v.window.contentView;
    if ([v isKindOfClass: NSPopUpButton.class]) { kind = @"choice"; words = [c titleOfSelectedItem]; [more appendFormat: @" items=%@", [[c itemTitles] componentsJoinedByString: @"|"]]; }
    else if ([v isKindOfClass: NSButton.class]) { kind = @"button"; words = [c title]; [more appendFormat: @" bezel=%d imagePosition=%d", (int) [c bezelStyle], (int) [c imagePosition]]; }
    else if ([v isKindOfClass: NSTextField.class]) { kind = [c isEditable] ? @"field" : @"text"; words = [c stringValue]; if ([c placeholderString]) [more appendFormat: @" placeholder='%@'", [c placeholderString]]; }
    else if ([v isKindOfClass: NSTextView.class]) { kind = @"editor"; words = [c string]; }
    else if ([v isKindOfClass: NSTableView.class]) { kind = @"table"; [more appendFormat: @" rows=%d rowHeight=%g columns=%d header=%d", (int) [c numberOfRows], [c rowHeight], (int) [c numberOfColumns], [c headerView] != nil]; }
    else if ([v isKindOfClass: NSSegmentedControl.class]) { kind = @"segments"; for (int i = 0; i < [c segmentCount]; i++) [more appendFormat: @" segment%d='%@'/%g", i, [c labelForSegment: i], [c widthForSegment: i]]; }
    else if ([v isKindOfClass: NSSlider.class]) { kind = @"slider"; [more appendFormat: @" from=%g to=%g ticks=%d", [c minValue], [c maxValue], (int) [c numberOfTickMarks]]; }
    else if ([v isKindOfClass: NSImageView.class]) kind = @"picture";
    else if ([v isKindOfClass: NSColorWell.class]) kind = @"colour";
    else if ([v isKindOfClass: NSBox.class]) { kind = @"box"; words = [c title]; }
    else if ([v isKindOfClass: NSControl.class]) kind = @"control";
    if (words.length == 0) words = v.accessibilityLabel ?: @"";
    if (words.length == 0) words = v.toolTip ?: @"";
    if ([v isKindOfClass: NSControl.class]) [more appendFormat: @" font=%g%@ size=%d on=%d action=%s", [[c font] pointSize], [[[c font] fontName] hasSuffix: @"Bold"] ? @"b" : @"", (int) [c controlSize], [c isEnabled], [c action] ? sel_getName([c action]) : "-"];
    NSRect r = [v convertRect: v.bounds toView: nil], all = [content convertRect: content.bounds toView: nil];
    printf("%s\t%d\t%s\t%s '%.80s'\t%g %g %g %g\t%s%s\n", panel, depth, object_getClassName(v), kind.UTF8String, plain(words).UTF8String, r.origin.x, NSMaxY(all) - NSMaxY(r), r.size.width, r.size.height, v.isHidden ? "hidden" : "", more.UTF8String);
    if ([v isKindOfClass: NSPopUpButton.class] || v.isHidden) return;
    int shown = 0;
    for (NSView *sub in v.subviews) { if ([v isKindOfClass: NSTableView.class] && ++shown > 4) break; walk(panel, sub, depth + 1); }
}

static void show(const char *name, NSWindow *w) {
    if (!w) { printf("%s\tnone\n", name); return; }
    rest(0.4);
    printf("%s\twindow %s '%s' frame=%s content=%s style=%lx min=%s max=%s level=%ld toolbar=%s\n", name, object_getClassName(w), w.title.UTF8String, NSStringFromSize(w.frame.size).UTF8String, NSStringFromRect(w.contentView.frame).UTF8String,
        (unsigned long) w.styleMask, NSStringFromSize(w.contentMinSize).UTF8String, NSStringFromSize(w.contentMaxSize).UTF8String, (long) w.level, w.toolbar.identifier.UTF8String);
    for (NSToolbarItem *i in w.toolbar.items) printf("%s\ttool '%s' %s action=%s tip='%s'\n", name, i.label.UTF8String, i.itemIdentifier.UTF8String, i.action ? sel_getName(i.action) : "-", i.toolTip.UTF8String);
    walk(name, w.contentView, 0);
    fflush(stdout);
}

static void attempt(const char *name, void (^what)(void)) { @try { what(); } @catch (NSException *e) { printf("%s\traises %s\n", name, e.reason.UTF8String); } fflush(stdout); }
static NSString *numbers(NSColor *c, NSColorSpace *space) {
    NSColor *in = [c colorUsingColorSpace: space]; if (!in) return @"-";
    CGFloat p[8]; [in getComponents: p]; NSMutableString *s = [NSMutableString string]; for (int i = 0; i < in.numberOfComponents; i++) [s appendFormat: @"%s%.4f", i ? " " : "", p[i]]; return s;
}

int main(void) { @autoreleasepool {
    printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyAccessory]; [NSApp finishLaunching];
    NSWindow *main = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 500, 300) styleMask: 15 backing: NSBackingStoreBuffered defer: NO];
    NSTextView *text = [[NSTextView alloc] initWithFrame: main.contentView.bounds]; text.string = @"quartz"; [main.contentView addSubview: text]; [main makeKeyAndOrderFront: nil]; [main makeFirstResponder: text];

    attempt("spelling", ^{ NSPanel *p = NSSpellChecker.sharedSpellChecker.spellingPanel; [p orderFront: nil]; show("spelling", p); [p orderOut: nil]; });
    attempt("substitutions", ^{ NSPanel *p = NSSpellChecker.sharedSpellChecker.substitutionsPanel; [p orderFront: nil]; show("substitutions", p); [p orderOut: nil]; });
    attempt("colours", ^{
        NSColorPanel *p = NSColorPanel.sharedColorPanel; p.showsAlpha = YES; [p orderFront: nil];
        static const char *const names[] = {"colours grey", "colours rgb", "colours cmyk", "colours hsb", "colours image", "colours lists", "colours wheel", "colours pencils"};
        for (int mode = 0; mode < 8; mode++) attempt(names[mode], ^{ p.mode = mode; show(names[mode], p); });
        // what the fields say for a colour, and what is chosen in the lists
        static struct { const char *name; double r, g, b; } tried[] = {{"blue", 0, 0, 1}, {"red", 1, 0, 0}, {"green", 0, 1, 0}, {"cyan", 0, 1, 1}, {"white", 1, 1, 1}, {"black", 0, 0, 0}, {"grey C0", .7529, .7529, .7529}, {"grey 80", .502, .502, .502}, {"005493", 0, .3294, .5765}, {"FFD479", 1, .8314, .4745}, {"mixed", .2, .5, .7}};
        for (int i = 0; i < sizeof tried / sizeof *tried; i++) for (int mode = 0; mode < 4; mode++) attempt("fields", ^{
            p.mode = mode; p.color = [NSColor colorWithSRGBRed: tried[i].r green: tried[i].g blue: tried[i].b alpha: 1]; rest(0.05);
            NSMutableArray *found = [NSMutableArray array], *stack = [NSMutableArray arrayWithObject: p.contentView];
            while (stack.count) { NSView *v = stack.firstObject; [stack removeObjectAtIndex: 0]; if (v.isHidden) continue; if ([v isKindOfClass: NSTextField.class] && [(NSTextField *) v isEditable]) [found addObject: [(NSTextField *) v stringValue]]; [stack addObjectsFromArray: v.subviews]; }
            printf("fields\t%s\tmode %d\t%s\n", tried[i].name, mode, [found componentsJoinedByString: @" | "].UTF8String);
        });
        [p orderOut: nil];
    });
    attempt("lists", ^{
        for (NSColorList *l in NSColorList.availableColorLists) {
            printf("list\t%s\teditable %d\t%d colours\n", l.name.UTF8String, l.isEditable, (int) l.allKeys.count); int i = 0;
            BOOL one = [l.name isEqual: @"Web Safe Colors"] || [l.name isEqual: @"Crayons"] || [l.name isEqual: @"System"] || [l.name isEqual: @"Developer"] || [l.name isEqual: @"Apple"]; if (!one) continue; // a list of the user's own stays his own
            for (NSString *k in l.allKeys) printf("list\t%s\t%d\t%s\t%s\n", l.name.UTF8String, i++, k.UTF8String, numbers([l colorWithKey: k], NSColorSpace.sRGBColorSpace).UTF8String);
        }
        double tests[][3] = {{0, 0, 1}, {1, 0, 0}, {0, 1, 0}, {0, 1, 1}, {1, 0, 1}, {1, 1, 0}, {1, 1, 1}, {0, 0, 0}, {.5, .5, .5}, {.2, .5, .7}, {.8, .4, .1}};
        for (int i = 0; i < 11; i++) { NSColor *c = [NSColor colorWithSRGBRed: tests[i][0] green: tests[i][1] blue: tests[i][2] alpha: 1]; printf("cmyk\t%g %g %g\tgeneric %s\tdevice %s\tgeneric grey %s\tgeneric rgb %s\n", tests[i][0], tests[i][1], tests[i][2], numbers(c, NSColorSpace.genericCMYKColorSpace).UTF8String, numbers(c, NSColorSpace.deviceCMYKColorSpace).UTF8String, numbers(c, NSColorSpace.genericGrayColorSpace).UTF8String, numbers(c, NSColorSpace.genericRGBColorSpace).UTF8String); }
    });
    attempt("fonts", ^{ NSFontPanel *p = [NSFontManager.sharedFontManager fontPanel: YES]; [p setPanelFont: [NSFont fontWithName: @"Helvetica" size: 14] isMultiple: NO]; [p orderFront: nil]; show("fonts", p);
        [p.toolbar.items enumerateObjectsUsingBlock: ^(NSToolbarItem *i, NSUInteger n, BOOL *stop) { if ([i.label isEqual: @"Typography Panel"]) [NSApp sendAction: i.action to: i.target from: i]; }]; rest(0.5);
        for (NSWindow *w in NSApp.windows) if ([w.className isEqual: @"NSTypographyPanel"] && w.isVisible) { show("typography", w); [w orderOut: nil]; }
        [p orderOut: nil]; });
    attempt("about", ^{ NSMutableAttributedString *credits = [[NSMutableAttributedString alloc] initWithString: @"First line of the credits\nSecond line"];
        [NSApp orderFrontStandardAboutPanelWithOptions: @{@"ApplicationName": @"Name", @"ApplicationVersion": @"1.2", @"Version": @"34", @"Credits": credits, @"Copyright": @"Copyright 2026 Somebody"}]; rest(0.3);
        for (NSWindow *w in NSApp.windows) if (w.isVisible && w != main && [w isKindOfClass: NSPanel.class]) { show("about", w); [w orderOut: nil]; } });
    attempt("customize", ^{ NSToolbar *bar = [[NSToolbar alloc] initWithIdentifier: @"panel-places"]; bar.allowsUserCustomization = YES; main.toolbar = bar; [bar runCustomizationPalette: nil]; rest(1);
        show("customize", main.attachedSheet); for (NSWindow *w in NSApp.windows) if ([w.className containsString: @"Toolbar"]) show("customize", w); });
    printf("END\n"); fflush(stdout); _exit(0);
} }

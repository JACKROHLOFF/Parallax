// What several unfamiliar apps do in their first seconds and where Darling stopped or answered something else (found by factory/objc/retrace.py): each line is one call and what macOS makes of it.
// Build: clang -framework Cocoa shared-stops.m
#import <Cocoa/Cocoa.h>
#include <setjmp.h>
#include <signal.h>
static sigjmp_buf back; // a call that ends the program is told as such, and the next one is made
static void ended(int s) { siglongjmp(back, s); }
static NSString *clean(id x) {
    NSString *t = x ? [x description] : @"nil";
    t = [t stringByReplacingOccurrencesOfString:@"0x[0-9a-f]+" withString:@"0x*" options:NSRegularExpressionSearch range:NSMakeRange(0, t.length)];
    t = [t stringByReplacingOccurrencesOfString:@"\n" withString:@" "];
    return t.length > 400 ? [t substringToIndex:400] : t;
}
#define TRY(what, ...) do { int s = sigsetjmp(back, 1); if (s) printf("%s ENDS the program: signal %d\n", what, s); else @autoreleasepool { @try { id r = ^id { __VA_ARGS__; }(); printf("%s: %s\n", what, clean(r).UTF8String); } @catch (NSException *e) { printf("%s raises %s: %s\n", what, e.name.UTF8String, clean(e.reason).UTF8String); } } } while (0)
#define B(x) @((x) ? 1 : 0)
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    for (int s = 1; s < 16; s++) if (s == SIGABRT || s == SIGSEGV || s == SIGBUS || s == SIGILL || s == SIGTRAP || s == SIGFPE) signal(s, ended);
    @autoreleasepool {
        [NSApplication sharedApplication];
        // lists made from nothing
        TRY("arrayWithObjects NULL 2", return [NSArray arrayWithObjects:NULL count:2]);
        TRY("arrayWithObjects NULL 0", return [NSArray arrayWithObjects:NULL count:0]);
        TRY("mutable arrayWithObjects NULL 2", return [NSMutableArray arrayWithObjects:NULL count:2]);
        TRY("setWithObjects NULL 2", return [NSSet setWithObjects:NULL count:2]);
        TRY("mutable setWithObjects NULL 2", return [NSMutableSet setWithObjects:NULL count:2]);
        TRY("orderedSet NULL 2", return [NSOrderedSet orderedSetWithObjects:NULL count:2]);
        TRY("dictionary NULL 2", return [NSDictionary dictionaryWithObjects:NULL forKeys:NULL count:2]);
        TRY("dictionary NULL keys", id o[1] = {@"a"}; return [NSDictionary dictionaryWithObjects:o forKeys:NULL count:1]);
        TRY("mutable dictionary NULL 2", return [NSMutableDictionary dictionaryWithObjects:NULL forKeys:NULL count:2]);
        TRY("array with nil", id o[2] = {@"a", nil}; return [NSArray arrayWithObjects:o count:2]);
        TRY("mutable array with nil", id o[2] = {@"a", nil}; return [NSMutableArray arrayWithObjects:o count:2]);
        TRY("indexPath NULL 0", return [NSIndexPath indexPathWithIndexes:NULL length:0]);
        // objects that -init leaves empty
        TRY("NSLocale init", return B([(id)[NSLocale alloc] performSelector:@selector(init)] != nil));
        TRY("NSLocale new class", return NSStringFromClass([[(id)[NSLocale alloc] performSelector:@selector(init)] class]));
        TRY("add NSLocale init", NSMutableArray *a = [NSMutableArray array]; [a addObject:[(id)[NSLocale alloc] performSelector:@selector(init)]]; return @(a.count));
        TRY("formatter setLocale init", NSDateFormatter *f = [[NSDateFormatter alloc] init]; [f setLocale:[(id)[NSLocale alloc] performSelector:@selector(init)]]; return B(f.locale != nil));
        TRY("NSTimeZone init", return B([[NSTimeZone alloc] init] != nil));
        TRY("NSCalendar init", return B([(id)[NSCalendar alloc] performSelector:@selector(init)] != nil));
        // bundles
        for (NSString *n in @[@"NSObject", @"NSString", @"NSThread", @"NSView", @"NSProxy"]) {
            NSBundle *b = [NSBundle bundleForClass:NSClassFromString(n)];
            printf("bundle of %s:\n", n.UTF8String);
            TRY(" path", return b.bundlePath); TRY(" url", return b.bundleURL); TRY(" resourceURL", return b.resourceURL); TRY(" resourcePath", return b.resourcePath);
            TRY(" loaded", return B(b.isLoaded)); TRY(" identifier", return b.bundleIdentifier); TRY(" executable", return b.executablePath); TRY(" info", return B(b.infoDictionary.count > 0)); TRY(" principal", return B(b.principalClass != nil));
        }
        TRY("bundle of nil", return [NSBundle bundleForClass:nil].bundlePath);
        TRY("bundleWithIdentifier empty", return [NSBundle bundleWithIdentifier:@""]);
        TRY("bundleWithIdentifier [NSString init]", return [NSBundle bundleWithIdentifier:[[NSString alloc] init]]);
        TRY("bundleWithIdentifier nil", return [NSBundle bundleWithIdentifier:nil]);
        TRY("bundleWithIdentifier unknown", return [NSBundle bundleWithIdentifier:@"no.such.bundle"]);
        // events asked for what they don't have
        NSEvent *other = [NSEvent otherEventWithType:NSEventTypeApplicationDefined location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil subtype:0 data1:0 data2:0];
        NSEvent *key = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil characters:@"a" charactersIgnoringModifiers:@"a" isARepeat:NO keyCode:0];
        NSEvent *mouse = [NSEvent mouseEventWithType:NSEventTypeLeftMouseDown location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil eventNumber:1 clickCount:2 pressure:1];
        NSEvent *enter = [NSEvent enterExitEventWithType:NSEventTypeMouseEntered location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil eventNumber:1 trackingNumber:2 userData:NULL];
        for (NSArray *p in @[@[@"other", other], @[@"key", key], @[@"mouse", mouse], @[@"enter", enter]]) {
            NSEvent *e = p[1]; printf("event %s:\n", [p[0] UTF8String]);
            TRY(" keyCode", return @(e.keyCode)); TRY(" characters", return e.characters); TRY(" ignoring", return e.charactersIgnoringModifiers); TRY(" repeat", return B(e.isARepeat)); TRY(" clickCount", return @(e.clickCount));
            TRY(" button", return @(e.buttonNumber)); TRY(" eventNumber", return @(e.eventNumber)); TRY(" pressure", return @(e.pressure)); TRY(" deltaX", return @(e.deltaX)); TRY(" scrollingDeltaX", return @(e.scrollingDeltaX));
            TRY(" precise", return B(e.hasPreciseScrollingDeltas)); TRY(" phase", return @(e.phase)); TRY(" momentum", return @(e.momentumPhase)); TRY(" subtype", return @(e.subtype)); TRY(" data1", return @(e.data1)); TRY(" data2", return @(e.data2));
            TRY(" trackingNumber", return @(e.trackingNumber)); TRY(" trackingArea", return e.trackingArea); TRY(" userData", return B(e.userData != NULL)); TRY(" magnification", return @(e.magnification)); TRY(" rotation", return @(e.rotation));
            TRY(" stage", return @(e.stage)); TRY(" absoluteX", return @(e.absoluteX)); TRY(" deviceID", return @(e.deviceID)); TRY(" uniqueID", return @(e.uniqueID)); TRY(" direction", return @(e.pressureBehavior)); TRY(" byApplying", return [e charactersByApplyingModifiers:0]);
            TRY(" touches", return e.allTouches); TRY(" inverted", return B(e.isDirectionInvertedFromDevice)); TRY(" window", return e.window);
        }
        // a thread for a method that isn't there
        TRY("detach unknown", [NSThread detachNewThreadSelector:@selector(noSuchThing:) toTarget:[NSObject class] withObject:nil]; return @"done");
        TRY("detach unknown of object", [NSThread detachNewThreadSelector:@selector(noSuchThing:) toTarget:[[[NSObject alloc] init] autorelease] withObject:nil]; return @"done");
        TRY("detach nil target", [NSThread detachNewThreadSelector:@selector(description) toTarget:nil withObject:nil]; return @"done");
        TRY("new thread's name", return [[[NSThread alloc] init] name]);
        TRY("main queue's name", return [[NSOperationQueue mainQueue] name]);
        // toolbar items as menu items
        NSToolbarItem *item = [[NSToolbarItem alloc] initWithItemIdentifier:@"Settings"];
        for (int i = 0; i < 4; i++) {
            if (i == 1) item.label = @"Settings";
            if (i == 2) { item.target = NSApp; item.action = @selector(terminate:); item.image = [NSImage imageNamed:NSImageNameActionTemplate]; }
            if (i == 3) item.view = [[NSButton alloc] initWithFrame:NSMakeRect(0, 0, 40, 20)];
            NSMenuItem *m = item.menuFormRepresentation; printf("toolbar item %d: ", i);
            printf("%s title '%s' action %s target %s image %d enabled %d represented %s key '%s' submenu %d again %d\n", m ? "has" : "none", m.title.UTF8String ?: "nil", m.action ? sel_getName(m.action) : "none", m.target ? (m.target == item ? "item" : m.target == NSApp ? "app" : "other") : "nil", m.image != nil, m.enabled, clean(m.representedObject).UTF8String, m.keyEquivalent.UTF8String, m.submenu != nil, m == item.menuFormRepresentation);
        }
        // colours asked for parts of another colour space
        for (NSArray *p in @[@[@"black", NSColor.blackColor], @[@"red", NSColor.redColor], @[@"label", NSColor.labelColor], @[@"cmyk", [NSColor colorWithDeviceCyan:0 magenta:0 yellow:0 black:1 alpha:1]], @[@"clear", NSColor.clearColor], @[@"pattern", [NSColor colorWithPatternImage:[[NSImage alloc] initWithSize:NSMakeSize(2, 2)]]]]) {
            NSColor *c = p[1]; printf("colour %s:\n", [p[0] UTF8String]);
            TRY(" red", return @(c.redComponent)); TRY(" green", return @(c.greenComponent)); TRY(" blue", return @(c.blueComponent)); TRY(" hue", return @(c.hueComponent)); TRY(" saturation", return @(c.saturationComponent)); TRY(" brightness", return @(c.brightnessComponent)); TRY(" white", return @(c.whiteComponent));
            TRY(" cyan", return @(c.cyanComponent)); TRY(" black", return @(c.blackComponent)); TRY(" alpha", return @(c.alphaComponent)); TRY(" space", return c.colorSpace); TRY(" components", return @(c.numberOfComponents)); TRY(" type", return @(c.type)); TRY(" catalog", return c.catalogNameComponent); TRY(" name", return c.colorNameComponent);
            TRY(" getRed", CGFloat r[4]; [c getRed:r green:r + 1 blue:r + 2 alpha:r + 3]; return @(r[0])); TRY(" getHue", CGFloat r[4]; [c getHue:r saturation:r + 1 brightness:r + 2 alpha:r + 3]; return @(r[0])); TRY(" getWhite", CGFloat r[2]; [c getWhite:r alpha:r + 1]; return @(r[0])); TRY(" getComponents", CGFloat r[8]; [c getComponents:r]; return @(r[0]));
            TRY(" patternImage", return B(c.patternImage != nil)); TRY(" CGColor", return B(c.CGColor != NULL));
        }
        // constraints that can't be
        NSView *v = [[NSView alloc] initWithFrame:NSZeroRect], *w = [[NSView alloc] initWithFrame:NSZeroRect], *in = [[NSView alloc] initWithFrame:NSZeroRect]; [v addSubview:in];
        TRY("trailing to centerY", return [(id)in.trailingAnchor constraintEqualToAnchor:(id)v.centerYAnchor]);
        TRY("trailing to left", return [in.trailingAnchor constraintEqualToAnchor:v.leftAnchor]);
        TRY("width to leading", return [(id)in.widthAnchor constraintEqualToAnchor:(id)v.leadingAnchor]);
        TRY("unrelated activated", NSLayoutConstraint *c = [v.topAnchor constraintEqualToAnchor:w.topAnchor]; c.active = YES; return @"active");
        TRY("no second item", return [NSLayoutConstraint constraintWithItem:in attribute:NSLayoutAttributeLeft relatedBy:NSLayoutRelationEqual toItem:nil attribute:NSLayoutAttributeNotAnAttribute multiplier:1 constant:3]);
        TRY("no first item", return [NSLayoutConstraint constraintWithItem:nil attribute:NSLayoutAttributeLeft relatedBy:NSLayoutRelationEqual toItem:v attribute:NSLayoutAttributeLeft multiplier:1 constant:3]);
        TRY("width to nothing", return B([NSLayoutConstraint constraintWithItem:in attribute:NSLayoutAttributeWidth relatedBy:NSLayoutRelationEqual toItem:nil attribute:NSLayoutAttributeNotAnAttribute multiplier:1 constant:3] != nil));
        TRY("anchor to nil", return [in.leadingAnchor constraintEqualToAnchor:nil]);
        // windows before they are shown
        for (NSNumber *s in @[@0, @1, @3, @15, @(15 | 32768), @8, @128, @(1 | 16)]) {
            NSWindow *n = [[NSWindow alloc] initWithContentRect:NSMakeRect(464, 245, 800, 600) styleMask:s.unsignedIntegerValue backing:NSBackingStoreBuffered defer:YES];
            NSRect f = n.frame, c = [n contentRectForFrameRect:f], l = n.contentLayoutRect;
            printf("window %d: frame %g %g %g %g content %g %g %g %g layout %g %g view %g zoomed %d occlusion %lu shadow %d opaque %d\n", s.intValue, f.origin.x, f.origin.y, f.size.width, f.size.height, c.origin.x, c.origin.y, c.size.width, c.size.height, l.size.width, l.size.height, n.contentView.frame.size.height, n.isZoomed, (unsigned long)n.occlusionState, n.hasShadow, n.isOpaque);
        }
        TRY("NSScrubber", NSScrubber *s = [[NSScrubber alloc] init]; return [NSString stringWithFormat:@"%@ items %ld selected %ld highlighted %ld mode %ld alignment %ld continuous %d arrows %d floats %d spacing %@ frame %@ back %@ selection %@ overlay %@", s.scrubberLayout.class, (long)s.numberOfItems, (long)s.selectedIndex, (long)s.highlightedIndex, (long)s.mode, (long)s.itemAlignment, s.isContinuous, s.showsArrowButtons, s.floatsSelectionViews, @(((NSScrubberFlowLayout *)s.scrubberLayout).itemSpacing), NSStringFromRect(s.frame), s.backgroundColor, s.selectionBackgroundStyle, s.selectionOverlayStyle]);
        TRY("view controller", NSViewController *c = [[NSViewController alloc] init]; return [NSString stringWithFormat:@"%@ %@ mask %lu", c.view.class, NSStringFromRect(c.view.frame), (unsigned long)c.view.autoresizingMask]);
        TRY("outline view's cell", NSOutlineView *o = [[NSOutlineView alloc] initWithFrame:NSZeroRect]; NSTableCellView *c = [[NSTableCellView alloc] initWithFrame:NSZeroRect]; return [NSString stringWithFormat:@"row %g cell %@ spacing %@", o.rowHeight, NSStringFromRect(c.frame), NSStringFromSize(o.intercellSpacing)]);
        TRY("status item", NSStatusItem *i = [NSStatusBar.systemStatusBar statusItemWithLength:NSVariableStatusItemLength]; NSString *r = [NSString stringWithFormat:@"%@ thickness %g", i.button.class, NSStatusBar.systemStatusBar.thickness]; [NSStatusBar.systemStatusBar removeStatusItem:i]; return r);
        TRY("characters", return NSStringFromClass([NSCharacterSet.whitespaceAndNewlineCharacterSet class]));
        TRY("mutable characters?", NSMutableCharacterSet *m = (id)NSCharacterSet.whitespaceAndNewlineCharacterSet; return B([m isKindOfClass:[NSMutableCharacterSet class]]));
    }
    return 0;
}

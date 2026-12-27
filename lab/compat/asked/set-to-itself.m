// Every object property that can be written: set it, let go of the value ourselves, set it to what it has already (window.contentView = window.contentView), and see whether the value is still alive.
// "gone at once" means that the first setting didn't keep it (weak, a copy, or refused); only "gone after" is a fault: the setter lets go of the old value before it takes the new one. macOS has none of those.
// clang -fno-objc-arc -framework Cocoa -framework QuartzCore. ./set-to-itself all: tells the good ones too
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#include "survive.h"
static int deaths; static char key;
@interface Sentinel : NSObject @end
@implementation Sentinel - (void)dealloc { deaths++; [super dealloc]; } @end
static id fresh(Class c) {
    @try {
        if (c == [NSString class]) return [[NSMutableString alloc] initWithFormat:@"text %d of some length", rand()];
        if (c == [NSColor class]) return [[NSColor colorWithCalibratedRed:0.1 green:0.2 blue:(rand() % 1000) / 1000.0 alpha:1] retain];
        if (c == [NSFont class]) return [[NSFont systemFontOfSize:9 + rand() % 500 / 10.0] retain];
        if (c == [NSImage class]) return [[NSImage alloc] initWithSize:NSMakeSize(16, 16)];
        if (c == [NSCursor class]) { NSImage *i = [[[NSImage alloc] initWithSize:NSMakeSize(16, 16)] autorelease]; return [[NSCursor alloc] initWithImage:i hotSpot:NSZeroPoint]; }
        if (c == [NSURL class]) return [[NSURL alloc] initWithString:[NSString stringWithFormat:@"file:///tmp/%d-some-file", rand()]];
        if ([c isSubclassOfClass:[NSView class]]) return [[c alloc] initWithFrame:NSMakeRect(0, 0, 40, 30)];
        if (c == [NSWindow class]) { NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 50, 50) styleMask:1 backing:2 defer:YES]; [w setReleasedWhenClosed:NO]; return w; }
        return [[c alloc] init];
    } @catch (id e) { return nil; }
}
static id owner(Class c) {
    @try {
        if ([c isSubclassOfClass:[NSWindow class]]) { NSWindow *w = [[c alloc] initWithContentRect:NSMakeRect(0, 0, 200, 100) styleMask:3 backing:2 defer:YES]; [w setReleasedWhenClosed:NO]; return w; }
        if ([c isSubclassOfClass:[NSView class]]) return [[c alloc] initWithFrame:NSMakeRect(0, 0, 200, 100)];
        return [[c alloc] init];
    } @catch (id e) { return nil; }
}
int main(int argc, char **argv) {
    BOOL all = argc > 1 && !strcmp(argv[1], "all");
    SURVIVE(argc, argv, 5);
    [NSApplication sharedApplication];
    for (NSString *cn in [@"NSWindow NSPanel NSView NSControl NSTextField NSSecureTextField NSSearchField NSTokenField NSButton NSPopUpButton NSComboBox NSSlider NSStepper NSSegmentedControl NSImageView NSProgressIndicator NSLevelIndicator NSDatePicker NSColorWell NSPathControl NSRuleEditor NSPredicateEditor NSScrollView NSClipView NSScroller NSRulerView NSTableView NSOutlineView NSTableColumn NSTableHeaderView NSTableRowView NSTableCellView NSBrowser NSCollectionView NSCollectionViewItem NSText NSTextView NSTextStorage NSLayoutManager NSTextContainer NSBox NSSplitView NSStackView NSGridView NSTabView NSTabViewItem NSVisualEffectView NSSwitch NSScrubber NSCell NSActionCell NSButtonCell NSTextFieldCell NSPopUpButtonCell NSImageCell NSSliderCell NSMenu NSMenuItem NSToolbar NSToolbarItem NSSearchToolbarItem NSMenuToolbarItem NSSharingServicePickerToolbarItem NSViewController NSWindowController NSSplitViewController NSSplitViewItem NSTabViewController NSPageController NSDocument NSPopover NSAlert NSStatusItem NSTouchBar NSCustomTouchBarItem NSPopoverTouchBarItem NSGroupTouchBarItem NSArrayController NSObjectController NSTreeController NSDictionaryController NSUserDefaultsController NSDrawer NSImage NSShadow NSParagraphStyle NSMutableParagraphStyle NSTextTab NSTextAttachment NSTextList NSPrintInfo NSPrintOperation NSAnimation NSViewAnimation NSGlyphInfo NSColorPanel NSFontPanel NSDraggingItem NSFilePromiseProvider NSClickGestureRecognizer NSTrackingArea NSUserInterfaceCompressionOptions NSDockTile NSStatusBarButton NSTextFinder NSTextInputContext NSUndoManager NSOperation NSOperationQueue NSDateFormatter NSNumberFormatter NSCalendar NSDateComponents NSURLComponents NSMutableURLRequest NSProgress NSSortDescriptor NSThread NSTimer NSTask NSUserActivity NSNetService NSByteCountFormatter NSDateIntervalFormatter NSMeasurementFormatter NSPersonNameComponents CALayer CAShapeLayer CATextLayer CAGradientLayer CAReplicatorLayer CAScrollLayer CATiledLayer CATransformLayer CAEmitterLayer CAEmitterCell CABasicAnimation CAKeyframeAnimation CAAnimationGroup CATransition CASpringAnimation" componentsSeparatedByString:@" "]) {
        Class c = NSClassFromString(cn); if (!c) continue;
        for (Class up = c; up && up != [NSObject class] && (up == c || up == class_getSuperclass(c)); up = class_getSuperclass(up)) {
            unsigned n = 0; objc_property_t *ps = class_copyPropertyList(up, &n);
            for (unsigned i = 0; i < n; i++) {
                NSString *name = @(property_getName(ps[i])), *at = @(property_getAttributes(ps[i]));
                if ([name hasPrefix:@"_"] || [at rangeOfString:@",R"].length || ![at hasPrefix:@"T@\""]) continue;
                NSString *type = [at substringFromIndex:3]; type = [type substringToIndex:[type rangeOfString:@"\""].location];
                NSRange lt = [type rangeOfString:@"<"]; if (lt.length) type = [type substringToIndex:lt.location];
                Class vc = NSClassFromString(type); if (!vc) continue;
                SEL set = NSSelectorFromString([NSString stringWithFormat:@"set%@%@:", [[name substringToIndex:1] uppercaseString], [name substringFromIndex:1]]), get = NSSelectorFromString(name);
                if (![c instancesRespondToSelector:set] || ![c instancesRespondToSelector:get]) continue;
                NSString *what = [NSString stringWithFormat:@"%@.%@", cn, name];
                if (!ASK([what UTF8String])) continue;
                const char *said = "fine"; id o = nil;
                @try {
                    @autoreleasepool { o = owner(c); }
                    if (!o) continue;
                    @autoreleasepool { id v = fresh(vc); if (!v) continue; objc_setAssociatedObject(v, &key, [[Sentinel new] autorelease], OBJC_ASSOCIATION_RETAIN); deaths = 0; [o performSelector:set withObject:v]; [v release]; }
                    id v = nil; @autoreleasepool { v = [o performSelector:get]; if (!v || !objc_getAssociatedObject(v, &key)) said = "gone at once"; }
                    if (deaths) said = "gone at once";
                    if (!strcmp(said, "fine")) {
                        @autoreleasepool { [o performSelector:set withObject:[o performSelector:get]]; }
                        if (deaths) said = "GONE AFTER";
                        else { @autoreleasepool { id w = [o performSelector:get]; if (w != v) said = "another one after"; } }
                    }
                } @catch (NSException *e) { said = "raises"; }
                if (all || !strcmp(said, "GONE AFTER") || !strcmp(said, "another one after")) printf("%s: %s\n", [what UTF8String], said);
                (void)o;
            }
            free(ps);
        }
    }
    printf("done\n"); return 0;
}

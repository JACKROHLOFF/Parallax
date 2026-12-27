// nibs.m APP.app CLASSES NIB|STORYBOARDC...: opens window files of an app, without the app's code, and writes down what stands in them. One JSON line for each window or view.
// Classes that only the app has are taken by their standard class (NSClassSwapper), outlets and bindings of theirs lead to a stand-in that takes everything.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

@interface NSObject (Takes) @end
@implementation NSObject (Takes)
- (void)setValue:(id)v forUndefinedKey:(NSString *)k { }
- (id)valueForUndefinedKey:(NSString *)k { return nil; }
@end
@interface StandInOwner : NSWindowController @end
@implementation StandInOwner
- (id)init { return [super initWithWindow:nil]; }
@end

static id plain(id s) { return [s isKindOfClass:[NSAttributedString class]] ? [s string] : s ?: @""; }
static NSString *kind(NSView *v) {
    if ([v isKindOfClass:[NSPopUpButton class]]) return @"pop-up"; if ([v isKindOfClass:[NSButton class]]) return @"button"; if ([v isKindOfClass:[NSSegmentedControl class]]) return @"segments"; if ([v isKindOfClass:[NSComboBox class]]) return @"combo box";
    if ([v isKindOfClass:[NSSearchField class]]) return @"search field"; if ([v isKindOfClass:[NSTextField class]]) return [(NSTextField *)v isEditable] ? @"field" : @"text"; if ([v isKindOfClass:[NSTextView class]]) return @"text view"; if ([v isKindOfClass:[NSTableView class]]) return @"table";
    if ([v isKindOfClass:[NSSlider class]]) return @"slider"; if ([v isKindOfClass:[NSImageView class]]) return @"picture"; if ([v isKindOfClass:[NSTabView class]]) return @"tabs"; if ([v isKindOfClass:[NSBox class]]) return @"box"; if ([v isKindOfClass:[NSStepper class]]) return @"stepper";
    if ([v isKindOfClass:[NSColorWell class]]) return @"colour"; if ([v isKindOfClass:[NSSwitch class]]) return @"switch"; if ([v isKindOfClass:[NSProgressIndicator class]]) return @"progress"; if ([v isKindOfClass:[NSStackView class]]) return @"stack"; if ([v isKindOfClass:[NSSplitView class]]) return @"split"; if ([v isKindOfClass:[NSScrollView class]]) return @"scroll view"; return @"view";
}
static NSString *text(NSView *v) {
    @try {
        if ([v isKindOfClass:[NSPopUpButton class]]) return [(NSPopUpButton *)v titleOfSelectedItem] ?: @""; if ([v isKindOfClass:[NSButton class]]) return [(NSButton *)v title] ?: @""; if ([v isKindOfClass:[NSTextField class]]) return [(NSTextField *)v stringValue] ?: @""; if ([v isKindOfClass:[NSBox class]]) return [(NSBox *)v title] ?: @"";
    } @catch (id e) { } return @"";
}
static NSArray *box(NSRect r) { return @[ @(round(r.origin.x * 2) / 2), @(round(r.origin.y * 2) / 2), @(round(r.size.width * 2) / 2), @(round(r.size.height * 2) / 2) ]; }
// from the top left of the window's content, as macOS's recordings count from the top left of the screen
static NSRect place(NSView *v, NSView *root) { NSRect r = [v convertRect:[v bounds] toView:nil]; r.origin.y = NSMaxY([root convertRect:[root bounds] toView:nil]) - NSMaxY(r); return r; }
// "drawn": where Interface Builder, which lays out with macOS's own AppKit, had put it: the frame in the file, before anything here is laid out. "own": it isn't bound by constraints, "at" and "drawn" in its superview
static NSMapTable *drawn; // view -> its box as decoded
static void before(NSView *v, NSView *root, int depth) { if (depth > 40) return; [drawn setObject:@[ box(place(v, root)), box([v frame]) ] forKey:v]; for (NSView *s in [[[v subviews] copy] autorelease]) before(s, root, depth + 1); }
static void walk(NSView *v, NSView *root, NSMutableArray *out, int depth) {
    if ([v isHidden] || depth > 40 || out.count > 1500) return;
    if (v != root) {
        NSMutableDictionary *d = [NSMutableDictionary dictionaryWithDictionary:@{ @"kind": kind(v), @"class": NSStringFromClass([v class]), @"text": text(v), @"at": box(place(v, root)), @"in": box([v frame]) }]; NSArray *was = [drawn objectForKey:v];
        if (was) { d[@"drawn"] = was[0]; d[@"drawn in"] = was[1]; } if ([v isKindOfClass:[NSControl class]]) d[@"size"] = @((int)[(NSControl *)v controlSize]);
        [out addObject:d];
    }
    for (NSView *s in [[[v subviews] copy] autorelease]) walk(s, root, out, depth + 1);
}
static void say(NSDictionary *d) {
    NSError *e = nil; NSData *j = nil; @try { j = [NSJSONSerialization dataWithJSONObject:d options:0 error:&e]; } @catch (id x) { }
    if (!j) { printf("{\"nib\":\"?\",\"error\":\"not written\"}\n"); } else { fwrite([j bytes], 1, [j length], stdout); putchar('\n'); } fflush(stdout);
}
static void turn(double s) { [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:s]]; }
static void window(NSString *nib, NSWindow *w, NSString *what) {
    @try {
        [w setReleasedWhenClosed:NO]; drawn = [[NSMapTable strongToStrongObjectsMapTable] retain]; NSArray *asked = box([[w contentView] frame]); before([w contentView], [w contentView], 0); [w layoutIfNeeded]; [w orderFront:nil]; turn(0.02); NSMutableArray *in = [NSMutableArray array]; walk([w contentView], [w contentView], in, 0);
        NSToolbar *t = [w toolbar]; NSMutableArray *items = [NSMutableArray array]; for (NSToolbarItem *i in [t items]) [items addObject:[i label] ?: @""];
        say(@{ @"nib": nib, @"what": what, @"title": [w title] ?: @"", @"class": NSStringFromClass([w class]), @"size": @[ @([[w contentView] frame].size.width), @([[w contentView] frame].size.height) ], @"frame": box([w frame]), @"asked": asked, @"in": in, @"toolbar": items }); [w orderOut:nil];
    } @catch (NSException *e) { say(@{ @"nib": nib, @"what": what, @"error": [NSString stringWithFormat:@"%@: %@", [e name], [e reason]] }); }
}
// the app's own classes, empty: LINES of name, tab, standard class. A name in the runtime's own writing (_TtC5Fluor...) is asked for by the name between dots too.
static void classes(NSString *path) {
    for (NSString *line in [[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:NULL] componentsSeparatedByString:@"\n"]) {
        NSArray *p = [line componentsSeparatedByString:@"\t"]; if ([p count] != 2) continue;
        const char *name = [p[0] UTF8String]; NSString *standard = [p[1] hasPrefix:@"IBNS"] ? [p[1] substringFromIndex:2] : p[1]; Class above = NSClassFromString(standard); if (objc_getClass(name) || NSClassFromString(p[0])) continue;
        Class c = objc_allocateClassPair(above ?: [NSObject class], name, 0); if (c) objc_registerClassPair(c);
    }
}
static void scene(NSString *name, id c, NSString *what) {
    if ([c isKindOfClass:[NSWindowController class]]) { if ([c window]) window(name, [c window], what); else say(@{ @"nib": name, @"what": what, @"error": @"no window" }); }
    else if ([c isKindOfClass:[NSViewController class]]) { NSWindow *w = [NSWindow windowWithContentViewController:c]; window(name, w, what); }
}
static void storyboard(NSString *path, NSString *name, NSBundle *app) {
    // NSStoryboard finds a storyboard by its name in a bundle: the folder of an .lproj or of Resources
    NSStoryboard *s = nil; NSDictionary *info = [NSDictionary dictionaryWithContentsOfFile:[path stringByAppendingPathComponent:@"Info.plist"]];
    @try { s = [NSStoryboard storyboardWithName:name bundle:app]; } @catch (NSException *e) { say(@{ @"nib": name, @"error": [NSString stringWithFormat:@"storyboard: %@", [e reason]] }); return; }
    if (!s) { say(@{ @"nib": name, @"error": @"no storyboard" }); return; }
    for (NSString *i in [[info[@"NSViewControllerIdentifiersToNibNames"] allKeys] sortedArrayUsingSelector:@selector(compare:)]) { @autoreleasepool {
        if ([i isEqual:info[@"NSStoryboardMainMenu"]]) continue;
        @try { id c = [[s instantiateControllerWithIdentifier:i] retain]; if (c) scene(name, c, i); else say(@{ @"nib": name, @"what": i, @"error": @"no controller" }); }
        @catch (NSException *e) { say(@{ @"nib": name, @"what": i, @"error": [NSString stringWithFormat:@"%@: %@", [e name], [e reason]] }); }
    } }
}
int main(int argc, char **argv) { @autoreleasepool {
    [NSApplication sharedApplication]; dlopen("/System/Library/Frameworks/WebKit.framework/WebKit", RTLD_NOW); dlopen("/System/Library/Frameworks/Quartz.framework/Quartz", RTLD_NOW);
    for (NSString *n in @[ @"WebView", @"WKWebView", @"PDFView" ]) if (!NSClassFromString(n)) objc_registerClassPair(objc_allocateClassPair([NSView class], [n UTF8String], 0)); // (parallel/bare has no WebKit)
    [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular]; [NSApp finishLaunching]; NSBundle *app = [NSBundle bundleWithPath:[NSString stringWithUTF8String:argv[1]]];
    classes([NSString stringWithUTF8String:argv[2]]);
    for (int i = 3; i < argc; i++) { @autoreleasepool {
        NSString *path = [NSString stringWithUTF8String:argv[i]], *name = [[path lastPathComponent] stringByDeletingPathExtension]; NSArray *tops = nil; int found = 0; printf("BEGIN %s\n", argv[i]); fflush(stdout);
        if ([[path pathExtension] isEqual:@"storyboardc"]) { storyboard(path, name, app); continue; }
        @try {
            NSNib *nib = [[NSNib alloc] initWithNibData:[NSData dataWithContentsOfFile:path] bundle:app]; if (!nib) { say(@{ @"nib": name, @"error": @"no NSNib" }); continue; }
            StandInOwner *owner = [StandInOwner new]; if (![nib instantiateWithOwner:owner topLevelObjects:&tops]) { say(@{ @"nib": name, @"error": @"not instantiated" }); continue; }
            [tops retain];
        } @catch (NSException *e) { say(@{ @"nib": name, @"error": [NSString stringWithFormat:@"%@: %@", [e name], [e reason]] }); continue; }
        for (id o in tops) {
            if ([o isKindOfClass:[NSWindow class]]) { window(name, o, @"window"); found++; }
            else if ([o isKindOfClass:[NSView class]]) {
                NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, [o frame].size.width, [o frame].size.height) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO]; [w setContentView:o]; window(name, w, @"view"); found++;
            }
        }
        if (!found) say(@{ @"nib": name, @"what": @"nothing to see", @"tops": @([tops count]) });
    } }
    printf("END\n"); fflush(stdout); _Exit(0);
} }

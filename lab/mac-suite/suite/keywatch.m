// keywatch.m: loaded into an app (DYLD_INSERT_LIBRARIES), it writes to stderr which key events the app gets, with its menu bar and windows. A diagnosis.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#include <unistd.h>
static IMP sendWas, equivalentWas;
static void menus(NSMenu *menu, int depth) {
    for (NSMenuItem *i in [menu itemArray]) {
        fprintf(stderr, "KEYWATCH %d %*s%s [%s %lx] %s target %s%s\n", getpid(), depth * 2, "", [[i title] UTF8String], [[i keyEquivalent] UTF8String], (long)[i keyEquivalentModifierMask], [i action] ? sel_getName([i action]) : "-", object_getClassName([i target]), [i isEnabled] ? "" : " (off)");
        if ([i hasSubmenu] && depth < 2) menus([i submenu], depth + 1);
    }
}
static void tree(NSView *v, int depth) {  // each view: its place, hidden or not, its layer and what that holds
    NSRect f = [v frame]; CALayer *l = [v layer];
    fprintf(stderr, "KEYWATCH tree %*s%s (%.0f %.0f %.0fx%.0f)%s%s", depth * 2, "", object_getClassName(v), f.origin.x, f.origin.y, f.size.width, f.size.height, [v isHidden] ? " hidden" : "", [v wantsLayer] ? " wantsLayer" : "");
    if (l) fprintf(stderr, " layer %s sublayers %ld contents %s", object_getClassName(l), (long)[[l sublayers] count], object_getClassName([l contents]));
    fprintf(stderr, "\n");
    for (NSView *c in [v subviews]) tree(c, depth + 1);
}
static void send(id self, SEL _cmd, NSEvent *e) {
    if ([e type] == NSEventTypeKeyDown) {
        fprintf(stderr, "KEYWATCH %d %s key '%s' %lx to window %ld %s, key window %s, main menu %s with %ld items, active %d, policy %ld\n", getpid(), getprogname(), [[e charactersIgnoringModifiers] UTF8String], (long)[e modifierFlags], (long)[e windowNumber],
            object_getClassName([e window]), object_getClassName([NSApp keyWindow]), object_getClassName([NSApp mainMenu]), (long)[[NSApp mainMenu] numberOfItems], [NSApp isActive], (long)[NSApp activationPolicy]);
        menus([NSApp mainMenu], 0);
    }
    NSEventType y = [e type];
    if (y == NSEventTypeLeftMouseDown || y == NSEventTypeLeftMouseUp || y == NSEventTypeMouseMoved || y == NSEventTypeMouseEntered || y == NSEventTypeMouseExited) {  // where does it go?
        NSWindow *w = [e window]; NSPoint p = [e locationInWindow]; NSView *frame = [[w contentView] superview], *v = y == NSEventTypeMouseEntered || y == NSEventTypeMouseExited ? nil : [frame hitTest:[frame convertPoint:p fromView:nil]];
        fprintf(stderr, "KEYWATCH %d %s mouse %ld at %.0f %.0f window %ld %s active %d moves %d;", getpid(), getprogname(), (long)y, p.x, p.y, (long)[e windowNumber], object_getClassName(w), [NSApp isActive], [w acceptsMouseMovedEvents]);
        NSRect wf = [w frame], cr = [w contentRectForFrameRect:wf], cv = [[w contentView] frame];
        fprintf(stderr, " style %#lx frame %.0fx%.0f content rect %.0f %.0f %.0fx%.0f content view %.0f %.0f %.0fx%.0f transparent bar %d title hidden %ld buttons %d%d%d;", (long)[w styleMask], wf.size.width, wf.size.height, cr.origin.x - wf.origin.x, cr.origin.y - wf.origin.y, cr.size.width, cr.size.height, cv.origin.x, cv.origin.y, cv.size.width, cv.size.height, [w titlebarAppearsTransparent], (long)[w titleVisibility], ![[w standardWindowButton:0] isHidden], ![[w standardWindowButton:1] isHidden], ![[w standardWindowButton:2] isHidden]);
        for (; v; v = [v superview]) { NSRect f = [v frame]; fprintf(stderr, " %s(%.0f %.0f %.0fx%.0f%s)", object_getClassName(v), f.origin.x, f.origin.y, f.size.width, f.size.height, [v mouseDownCanMoveWindow] ? " drags" : ""); }
        fprintf(stderr, "\n");
        if (y == NSEventTypeLeftMouseUp) tree(frame, 0);
    }
    ((void (*)(id, SEL, id))sendWas)(self, _cmd, e);
}
static BOOL equivalent(id self, SEL _cmd, NSEvent *e) {
    BOOL did = ((BOOL (*)(id, SEL, id))equivalentWas)(self, _cmd, e);
    fprintf(stderr, "KEYWATCH %d %s performKeyEquivalent: %s\n", getpid(), object_getClassName(self), did ? "done" : "no");
    return did;
}
static void hook(void) {
    if (!NSApp) return;
    Method m = class_getInstanceMethod(object_getClass(NSApp), @selector(sendEvent:)); IMP now = method_getImplementation(m);
    if (now == (IMP)send) return;
    fprintf(stderr, "KEYWATCH %d %s is a %s\n", getpid(), getprogname(), object_getClassName(NSApp));
    sendWas = now; class_replaceMethod(object_getClass(NSApp), @selector(sendEvent:), (IMP)send, method_getTypeEncoding(m));
    m = class_getInstanceMethod([NSMenu class], @selector(performKeyEquivalent:)); equivalentWas = method_setImplementation(m, (IMP)equivalent);
}
@interface KeyWatch : NSObject @end
@implementation KeyWatch
+ (void)finished:(NSNotification *)n { hook(); }
@end
__attribute__((constructor)) static void start(void) {
    for (NSString *name in @[@"NSApplicationWillFinishLaunchingNotification", @"NSApplicationDidFinishLaunchingNotification", @"NSWindowDidBecomeKeyNotification", @"NSWindowDidUpdateNotification"])
        [[NSNotificationCenter defaultCenter] addObserver:[KeyWatch class] selector:@selector(finished:) name:name object:nil];
}

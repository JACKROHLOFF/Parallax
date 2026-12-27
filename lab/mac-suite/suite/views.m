// views.m: loaded into a Mac program (look.sh, or WATCH=views with drive.py), it writes down every window with all its views: /tmp/views-N.txt, after VIEWS_AT seconds
// (default "6"; several with commas). For each view its class, frame, whether it counts downwards, what makes it invisible, its colours, its text, and the constraints
// that hold its size and place (VIEWS_CONSTRAINTS=1). For each web view also /tmp/views-N-page-M.txt: the layers that its page has sent, then what the page says about its elements
// (or the answer to the script VIEWS_ASK; no spaces in it). VIEWS_LAYERS=1: the layers of other views as well, views-N-layers-M.txt. With VIEWS_PICTURES=1 the picture that each layer shows, views-N-page-M-K.png.
#import <Cocoa/Cocoa.h>
#import <QuartzCore/QuartzCore.h>
#import <IOSurface/IOSurface.h>
#include <objc/message.h>
#include <stdio.h>
#include <stdlib.h>

static NSString *colour(id c) {
    if (![c isKindOfClass: [NSColor class]]) return c ? [c description] : @"none";
    NSColor *rgb = [c colorUsingColorSpaceName: NSCalibratedRGBColorSpace];
    return rgb ? [NSString stringWithFormat: @"%.2f %.2f %.2f/%.2f", [rgb redComponent], [rgb greenComponent], [rgb blueComponent], [rgb alphaComponent]] : [c description];
}

static id ask(id object, NSString *key) {
    @try { return [object valueForKey: key]; } @catch (id e) { return nil; }
}

// VIEWS_PICTURES=1: what a layer shows, as a picture of its own: views-N-page-M-K.png. Says how many of its pixels aren't clear.
static void save(FILE *out, id contents, NSString *to) {
    static int pictures;
    NSBitmapImageRep *rep = nil;
    if (CFGetTypeID((CFTypeRef) contents) == CGImageGetTypeID())
        rep = [[[NSBitmapImageRep alloc] initWithCGImage: (CGImageRef) contents] autorelease];
    else if (CFGetTypeID((CFTypeRef) contents) == IOSurfaceGetTypeID()) {
        IOSurfaceRef surface = (IOSurfaceRef) contents;
        IOSurfaceLock(surface, kIOSurfaceLockReadOnly, NULL);
        CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
        CGContextRef context = CGBitmapContextCreate(IOSurfaceGetBaseAddress(surface), IOSurfaceGetWidth(surface), IOSurfaceGetHeight(surface), 8, IOSurfaceGetBytesPerRow(surface), space,
            kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
        CGImageRef image = context ? CGBitmapContextCreateImage(context) : NULL;
        if (image) rep = [[[NSBitmapImageRep alloc] initWithCGImage: image] autorelease];
        CGImageRelease(image); CGContextRelease(context); CGColorSpaceRelease(space);
        IOSurfaceUnlock(surface, kIOSurfaceLockReadOnly, NULL);
    }
    if (!rep) return;
    long seen = 0, looked = 0;
    for (NSInteger y = 0; y < [rep pixelsHigh]; y += 3) for (NSInteger x = 0; x < [rep pixelsWide]; x += 3, looked++) seen += [[rep colorAtX: x y: y] alphaComponent] > 0;
    fprintf(out, " picture %d: %ld x %ld, %.1f%% isn't clear", ++pictures, (long) [rep pixelsWide], (long) [rep pixelsHigh], looked ? 100. * seen / looked : 0);
    [[rep representationUsingType: NSPNGFileType properties: @{}] writeToFile: [NSString stringWithFormat: @"%@-%d.png", [to stringByDeletingPathExtension], pictures] atomically: NO];
}

static NSString *pagePath;

// The layers below a web view: what its page has sent to be shown.
static void layers(FILE *out, CALayer *l, int depth) {
    CGRect f = [l frame];
    id contents = [l contents];
    fprintf(out, "%*s%s '%s' %g %g %g x %g", depth * 2, "", [NSStringFromClass([l class]) UTF8String], [[l name] UTF8String] ?: "", f.origin.x, f.origin.y, f.size.width, f.size.height);
    if (!CGPointEqualToPoint([l bounds].origin, CGPointZero)) fprintf(out, " bounds from %g %g", [l bounds].origin.x, [l bounds].origin.y);
    if ([l isHidden]) fprintf(out, " HIDDEN");
    if ([l opacity] != 1) fprintf(out, " opacity %g", [l opacity]);
    if ([l zPosition] != 0) fprintf(out, " z %g", [l zPosition]);
    if ([l masksToBounds]) fprintf(out, " clips");
    if ([l mask]) fprintf(out, " mask");
    if (!CATransform3DIsIdentity([l transform])) fprintf(out, " transform");
    if ([l backgroundColor]) fprintf(out, " ground %s", [colour([NSColor colorWithCGColor: [l backgroundColor]]) UTF8String]);
    if (contents) fprintf(out, " contents %s scale %g", [NSStringFromClass([contents class]) UTF8String], [l contentsScale]);
    if (contents && getenv("VIEWS_PICTURES")) @try { save(out, contents, pagePath); } @catch (id e) { fprintf(out, " no picture: %s", [[e description] UTF8String]); }
    for (NSString *key in [l animationKeys]) fprintf(out, " animation %s", [key UTF8String]);
    fprintf(out, "\n");
    for (CALayer *k in [l sublayers]) layers(out, k, depth + 1);
}

// What the page says about each element that has a text of its own, a colour or a picture: views-N-page-M.txt.
static const char pageSays[] = "(() => { const out = [location.href + ' ' + innerWidth + 'x' + innerHeight + ' scale ' + devicePixelRatio + ' ' + document.readyState + ' fonts ' + document.fonts.status];"
    "for (const e of document.querySelectorAll('body, body *')) { const s = getComputedStyle(e), r = e.getBoundingClientRect(); if (out.length > 400) break;"
    "const text = [...e.childNodes].filter(n => n.nodeType == 3).map(n => n.data).join('').trim(); let depth = 0; for (let p = e; p = p.parentElement;) depth++;"
    "out.push(' '.repeat(depth) + e.tagName.toLowerCase() + (e.className && e.className.baseVal === undefined ? '.' + String(e.className).replace(/ +/g, '.') : '') + ' ' + [r.x, r.y, r.width, r.height].map(Math.round).join(' ')"
    "+ (s.display == 'none' ? ' display none' : '') + (s.visibility != 'visible' ? ' ' + s.visibility : '') + (s.opacity != 1 ? ' opacity ' + s.opacity : '') + (s.position != 'static' ? ' ' + s.position : '') + (s.zIndex != 'auto' ? ' z ' + s.zIndex : '')"
    "+ (s.overflowY != 'visible' ? ' overflow ' + s.overflowY : '') + (s.contain != 'none' ? ' contain ' + s.contain : '') + (s.animationName != 'none' ? ' animation ' + s.animationName : '') + (s.transform != 'none' ? ' ' + s.transform : '')"
    "+ (s.backgroundColor != 'rgba(0, 0, 0, 0)' ? ' ground ' + s.backgroundColor : '') + (text ? ' ' + s.color + (s.webkitTextFillColor != s.color ? ' fill ' + s.webkitTextFillColor : '') + ' ' + s.fontSize + ' ' + s.fontFamily.slice(0, 60) + ' ' + JSON.stringify(text.slice(0, 60)) : '')); }"
    "return out.join('\\n'); })()";

// VIEWS_LAYERS=1: the layers of every view that is the topmost one with a layer: views-N-layers-M.txt.
static void layersOf(NSView *v, int n) {
    static int trees;
    pagePath = [NSString stringWithFormat: @"/tmp/views-%d-layers-%d.txt", n, ++trees];
    FILE *out = fopen([pagePath UTF8String], "w");
    if (!out) return;
    fprintf(out, "%s\n", [NSStringFromClass([v class]) UTF8String]);
    layers(out, [v layer], 0);
    fclose(out);
}

static void page(NSView *web, int n) {
    static int pages;
    NSString *to = [NSString stringWithFormat: @"/tmp/views-%d-page-%d.txt", n, ++pages];
    FILE *out = fopen([to UTF8String], "w");
    if (!out) return;
    pagePath = to;
    layers(out, [web layer], 0);
    fclose(out);
    [(id) web evaluateJavaScript: [NSString stringWithUTF8String: getenv("VIEWS_ASK") ?: pageSays] completionHandler: ^(id said, NSError *error) {
        FILE *more = fopen([to UTF8String], "a");
        if (!more) return;
        fprintf(more, "\n%s\n", [[(error ? (id) error : said) description] UTF8String]);
        fclose(more);
    }];
}

static int written;

static void view(FILE *out, NSView *v, int depth) {
    NSRect f = [v frame];
    fprintf(out, "%*s%s %g %g %g x %g%s%s", depth * 2, "", [NSStringFromClass([v class]) UTF8String], f.origin.x, f.origin.y, f.size.width, f.size.height, [v isFlipped] ? "" : " up", [v isHidden] ? " HIDDEN" : "");
    if (!NSEqualPoints([v bounds].origin, NSZeroPoint) || !NSEqualSizes([v bounds].size, f.size)) fprintf(out, " bounds %s", [NSStringFromRect([v bounds]) UTF8String]);
    if ([v alphaValue] != 1) fprintf(out, " alpha %g", [v alphaValue]);
    if ([v isKindOfClass: NSClassFromString(@"WKWebView")]) page(v, written);
    else if ([v layer] && ![[v superview] layer] && getenv("VIEWS_LAYERS")) layersOf(v, written);
    if ([v wantsLayer]) fprintf(out, " layer%s", [[v layer] backgroundColor] ? [[NSString stringWithFormat: @"(%@)", colour([NSColor colorWithCGColor: [[v layer] backgroundColor]])] UTF8String] : "");
    if ([v respondsToSelector: @selector(drawsBackground)]) fprintf(out, " ground %s", [(id) v drawsBackground] ? [colour(ask(v, @"backgroundColor")) UTF8String] : "clear");
    else if ([v respondsToSelector: @selector(backgroundColor)]) fprintf(out, " ground %s", [colour(ask(v, @"backgroundColor")) UTF8String]);
    if ([v isKindOfClass: [NSVisualEffectView class]]) fprintf(out, " material %ld blending %ld state %ld", (long) [(NSVisualEffectView *) v material], (long) [(NSVisualEffectView *) v blendingMode], (long) [(NSVisualEffectView *) v state]);
    if ([v isKindOfClass: [NSControl class]]) {
        NSCell *cell = [(NSControl *) v cell];
        fprintf(out, " cell %s", cell ? [NSStringFromClass([cell class]) UTF8String] : "none");
        if ([v isKindOfClass: [NSTextField class]]) fprintf(out, " '%.60s' %s %gpt", [[(NSControl *) v stringValue] UTF8String] ?: "", [colour([(NSTextField *) v textColor]) UTF8String], [[(NSControl *) v font] pointSize]);
    }
    NSImage *image = [v isKindOfClass: [NSImageView class]] || [v isKindOfClass: [NSButton class]] ? [(NSImageView *) v image] : nil;
    if (image) {
        fprintf(out, " image %s %g x %g%s", [[image name] UTF8String] ?: "", [image size].width, [image size].height, [image isTemplate] ? " template" : "");
        for (NSImageRep *rep in [image representations]) fprintf(out, " [%s %g x %g, %ld x %ld pixels]", [NSStringFromClass([rep class]) UTF8String], [rep size].width, [rep size].height, (long) [rep pixelsWide], (long) [rep pixelsHigh]);
        if ([v isKindOfClass: [NSImageView class]]) fprintf(out, " scaling %lu", (unsigned long) [(NSImageView *) v imageScaling]);
    }
    if ([v isKindOfClass: [NSTableView class]]) for (NSTableColumn *c in [(NSTableView *) v tableColumns]) fprintf(out, " column %s %g (%g to %g, resizing %lu)", [[[c identifier] description] UTF8String], [c width], [c minWidth], [c maxWidth], (unsigned long) [c resizingMask]);
    if ([v isKindOfClass: [NSTableView class]]) fprintf(out, " autoresizing style %ld, style %ld, rows %ld", (long) [(NSTableView *) v columnAutoresizingStyle], (long) [[(id) v valueForKey: @"style"] integerValue], (long) [(NSTableView *) v numberOfRows]);
    if ([v isKindOfClass: [NSText class]]) fprintf(out, " text '%.40s'%s", [[(NSText *) v string] UTF8String] ?: "", [(NSText *) v isFieldEditor] ? " (field editor)" : "");
    if (getenv("VIEWS_CONSTRAINTS")) {
        fprintf(out, "%s", [v translatesAutoresizingMaskIntoConstraints] ? [[NSString stringWithFormat: @" mask %lu", (unsigned long) [v autoresizingMask]] UTF8String] : " auto");
        for (NSLayoutConstraint *c in [v constraints]) fprintf(out, "\n%*s| %s", depth * 2 + 2, "", [[c description] UTF8String]);
    }
    fprintf(out, "\n");
    for (NSView *s in [v subviews]) view(out, s, depth + 1);
}

static void write_down(int n) {
    written = n;
    FILE *out = fopen([[NSString stringWithFormat: @"/tmp/views-%d.txt", n] UTF8String], "w");
    if (!out) { perror("views: /tmp"); return; }
    for (NSScreen *s in [NSScreen screens]) fprintf(out, "screen %s, free %s\n", [NSStringFromRect([s frame]) UTF8String], [NSStringFromRect([s visibleFrame]) UTF8String]);
    for (NSWindow *w in [NSApp windows]) {
        fprintf(out, "\nWINDOW %s '%s' %s level %ld style 0x%lx%s%s%s ground %s, content %s, first responder %s, toolbar %s\n", [NSStringFromClass([w class]) UTF8String], [[w title] UTF8String] ?: "", [NSStringFromRect([w frame]) UTF8String],
            (long) [w level], (unsigned long) [w styleMask], [w isVisible] ? "" : " not shown", [w isKeyWindow] ? " key" : "", [w isMainWindow] ? " main" : "", [colour([w backgroundColor]) UTF8String], [NSStringFromRect([[w contentView] frame]) UTF8String],
            [NSStringFromClass([[w firstResponder] class]) UTF8String], [w toolbar] ? [[[w toolbar] identifier] UTF8String] : "none");
        if ([w isVisible]) @try { view(out, [[w contentView] superview] ?: [w contentView], 1); } @catch (id e) { fprintf(out, "stopped: %s\n", [[e description] UTF8String]); }
    }
    fclose(out);
}

// STATUS_AT="5,9:right": clicks on the application's first icon in the menu bar after so many seconds, as the desktop's panel does it.
static void click_status_item(BOOL right) {
    id bar = [NSStatusBar systemStatusBar];
    NSArray *items = ask(bar, @"statusItems");
    SEL click = sel_registerName("_sendActionForClick:");
    if (![items count] || ![items[0] respondsToSelector: click]) { fprintf(stderr, "views: no icon in the menu bar\n"); return; }
    NSStatusItem *item = items[0];
    fprintf(stderr, "views: click on the icon at %s, menu %lu, action %s\n", [NSStringFromRect([[[item button] window] frame]) UTF8String], (unsigned long) [[item menu] numberOfItems],
            sel_getName([[item button] action]));
    if ([item menu]) [[item button] performClick: nil];
    else ((void (*)(id, SEL, BOOL)) objc_msgSend)(item, click, right);
    fprintf(stderr, "views: the click is over\n");
}

__attribute__((constructor)) static void begin(void) {
    int n = 0;
    if (getenv("STATUS_AT"))
        for (NSString *t in [[NSString stringWithUTF8String: getenv("STATUS_AT")] componentsSeparatedByString: @","])
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t) ([t doubleValue] * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{ click_status_item([t hasSuffix: @":right"]); });
    for (NSString *t in [[NSString stringWithUTF8String: getenv("VIEWS_AT") ?: "6"] componentsSeparatedByString: @","]) {
        int number = ++n;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t) ([t doubleValue] * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{ write_down(number); fprintf(stderr, "views: %d written\n", number); });
    }
}

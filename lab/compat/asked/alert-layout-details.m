// Asked by the cloud lab, 26 December 2026: what alert-layout.m leaves open. When does the icon stand at the left instead of in the middle, when do two buttons stand below each other,
// how wide does an accessory view make the alert, how do help, "don't ask again" and an accessory view stand together, and how is the text set?
// Why it matters: 262 of 286 alerts that apps showed us on macOS 27.3.1 are 260 wide; Darling's are 420, laid out as on macOS 10.14. Every app has alerts.
// Build: clang -framework AppKit alert-layout-details.m -o alert-layout-details (no ARC). Shows nothing on the screen.
#import <AppKit/AppKit.h>
#include <stdio.h>

static NSString *words(int n) {
    NSMutableArray *some = [NSMutableArray array];
    for (int i = 0; i < n; i++) [some addObject: @[ @"some", @"words", @"that", @"make", @"a", @"text", @"longer" ][i % 7]];
    return [some componentsJoinedByString: @" "];
}

static void views(NSView *view, NSMutableString *line) {
    for (NSView *one in view.subviews) {
        NSString *kind = [one isKindOfClass: [NSImageView class]] ? @"icon" : [one isKindOfClass: [NSButton class]] ? [NSString stringWithFormat: @"button'%@'", [(NSButton *)one title]] : [one isKindOfClass: [NSTextField class]] && one.tag != 77 ? @"text" : one.tag == 77 ? @"accessory" : nil;
        NSRect r = [one.superview convertRect: one.frame toView: nil];
        if (kind && !one.isHiddenOrHasHiddenAncestor) [line appendFormat: @" | %@ %g %g %g %g", kind, r.origin.x, r.origin.y, r.size.width, r.size.height];
        if (![one isKindOfClass: [NSControl class]]) views(one, line);
    }
}

static void ask(const char *name, NSString *message, NSString *more, NSArray *buttons, NSSize accessory, BOOL help, BOOL suppress, BOOL look) {
    @autoreleasepool {
        NSAlert *alert = [[NSAlert new] autorelease];
        alert.messageText = message; alert.informativeText = more;
        for (NSString *b in buttons) [alert addButtonWithTitle: b];
        if (accessory.width > 0) { NSTextField *f = [[[NSTextField alloc] initWithFrame: NSMakeRect(0, 0, accessory.width, accessory.height)] autorelease]; f.tag = 77; alert.accessoryView = f; }
        alert.showsHelp = help; alert.showsSuppressionButton = suppress;
        [alert layout];
        NSMutableString *line = [NSMutableString string]; views(alert.window.contentView, line);
        printf("%s: %g x %g%s\n", name, alert.window.frame.size.width, alert.window.frame.size.height, line.UTF8String);
        if (look) for (NSView *one in alert.window.contentView.subviews) if ([one isKindOfClass: [NSTextField class]]) {
            NSTextField *f = (NSTextField *)one; NSAttributedString *a = f.attributedStringValue; NSParagraphStyle *p = a.length ? [a attribute: NSParagraphStyleAttributeName atIndex: 0 effectiveRange: NULL] : nil;
            printf("    text \"%.20s\" font %s %g colour %s alignment %ld paragraph %s selectable %d lines %ld\n", f.stringValue.UTF8String, f.font.fontName.UTF8String, f.font.pointSize, f.textColor.description.UTF8String, (long)f.alignment,
                   p ? [NSString stringWithFormat: @"%ld break %ld", (long)p.alignment, (long)p.lineBreakMode].UTF8String : "none", f.selectable, (long)f.maximumNumberOfLines);
        }
    }
}

int main(void) {
    @autoreleasepool {
        printf("%s\n", [NSString stringWithFormat: @"macOS %@", [NSProcessInfo processInfo].operatingSystemVersionString].UTF8String);
        [NSApplication sharedApplication]; NSSize no = NSZeroSize; NSArray *ok = @[ @"OK" ];
        ask("plain", @"Short", @"Some words more.", ok, no, NO, NO, YES);
        for (int n = 1; n <= 60; n += n < 24 ? 1 : 6) ask([NSString stringWithFormat: @"more %d words", n].UTF8String, @"Short", words(n), ok, no, NO, NO, n == 3 || n == 20 || n == 54);
        for (int n = 1; n <= 40; n += 3) ask([NSString stringWithFormat: @"message %d words", n].UTF8String, words(n), @"More.", ok, no, NO, NO, n == 40);
        for (int n = 60; n <= 700; n += 80) ask([NSString stringWithFormat: @"long %d words", n].UTF8String, @"Short", words(n), ok, no, NO, NO, NO);
        for (int n = 1; n <= 24; n++) { NSString *t = [@"abcdefghijklmnopqrstuvwxyz" substringToIndex: n]; ask([NSString stringWithFormat: @"two buttons, one of %d letters", n].UTF8String, @"Short", @"More.", @[ t, @"No" ], no, NO, NO, NO); }
        ask("second longer", @"Short", @"More.", @[ @"No", @"abcdefghijklmnopqr" ], no, NO, NO, NO);
        ask("very long button", @"Short", @"More.", @[ @"A button whose title is far too long for one line of it" ], no, NO, NO, NO);
        for (int w = 40; w <= 640; w += 20) ask([NSString stringWithFormat: @"accessory %d wide", w].UTF8String, @"Short", @"More.", @[ @"OK", @"Cancel" ], NSMakeSize(w, 30), NO, NO, NO);
        ask("accessory without more", @"Short", @"", ok, NSMakeSize(200, 30), NO, NO, NO);
        ask("help", @"Short", @"More.", ok, no, YES, NO, YES); ask("suppress", @"Short", @"More.", ok, no, NO, YES, NO);
        ask("help and suppress", @"Short", @"More.", ok, no, YES, YES, NO); ask("suppress and accessory", @"Short", @"More.", ok, NSMakeSize(200, 30), NO, YES, NO);
        ask("all", @"Short", @"More.", @[ @"One", @"Two", @"Three" ], NSMakeSize(200, 30), YES, YES, NO); ask("suppress without more", @"Short", @"", ok, no, NO, YES, NO);
        ask("help, long", @"Short", words(40), ok, no, YES, NO, NO); ask("three short buttons", @"Short", @"More.", @[ @"A", @"B", @"C" ], no, NO, NO, NO);
        ask("cancel first", @"Short", @"More.", @[ @"Cancel", @"OK" ], no, NO, NO, NO); ask("no buttons added", @"Short", @"More.", @[], no, NO, NO, NO);
        NSAlert *own = [[NSAlert new] autorelease]; own.messageText = @"Short"; own.informativeText = @"More."; own.icon = [[[NSImage alloc] initWithSize: NSMakeSize(128, 32)] autorelease]; [own layout];
        NSMutableString *line = [NSMutableString string]; views(own.window.contentView, line); printf("an icon of 128 x 32: %g x %g%s\n", own.window.frame.size.width, own.window.frame.size.height, line.UTF8String);
        own.icon = [[[NSImage alloc] initWithSize: NSZeroSize] autorelease]; [own layout]; line = [NSMutableString string]; views(own.window.contentView, line); printf("an icon of no size: %g x %g%s\n", own.window.frame.size.width, own.window.frame.size.height, line.UTF8String);
    }
    return 0;
}

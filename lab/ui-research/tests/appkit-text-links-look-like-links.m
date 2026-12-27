// guest test: a link in a text view looks like one: in the link colour, underlined, whatever colour the text has itself.
// Where the right answer comes from: NSTextView documentation, linkTextAttributes ("the attributes used to draw the onscreen presentation of link text"; the default "specifies blue text with a single underline and the pointing hand cursor").
// NEEDS WINDOWS: no (the view draws into a bitmap). Control check: red text is drawn red.
#import <AppKit/AppKit.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
// How many pixels are clearly red, how many clearly blue.
static void colours(NSTextView *v, int *red, int *blue) {
    NSBitmapImageRep *b = [v bitmapImageRepForCachingDisplayInRect: [v bounds]]; [v cacheDisplayInRect: [v bounds] toBitmapImageRep: b]; *red = *blue = 0;
    for (NSInteger y = 0; y < [b pixelsHigh]; y++) for (NSInteger x = 0; x < [b pixelsWide]; x++) { NSColor *c = [[b colorAtX: x y: y] colorUsingColorSpace: [NSColorSpace sRGBColorSpace]];
        if ([c alphaComponent] < 0.5) continue; CGFloat r = [c redComponent], g = [c greenComponent], u = [c blueComponent]; if (r > u + 0.3 && r > g + 0.3) (*red)++; if (u > r + 0.3) (*blue)++; }
}
static NSString *seen(NSTextView *v) { int r, b; colours(v, &r, &b); return r > 20 && b > 20 ? @"both" : r > 20 ? @"red" : b > 20 ? @"blue" : @"neither"; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSTextView *v = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 300, 60)]; [v setAppearance: [NSAppearance appearanceNamed: NSAppearanceNameAqua]]; [v setDrawsBackground: YES]; [v setBackgroundColor: [NSColor whiteColor]];
    NSDictionary *plain = @{ NSFontAttributeName: [NSFont boldSystemFontOfSize: 28], NSForegroundColorAttributeName: [NSColor redColor] };
    NSMutableDictionary *link = [plain mutableCopy]; link[NSLinkAttributeName] = [NSURL URLWithString: @"https://example.com/"];
    [[v textStorage] setAttributedString: [[NSAttributedString alloc] initWithString: @"HHHHHH" attributes: plain]]; same("control: red text is red", seen(v), @"red");
    NSDictionary *d = [v linkTextAttributes]; same("links have a colour of their own", d[NSForegroundColorAttributeName] != nil ? @"yes" : @"no", @"yes");
    same("and an underline", [d[NSUnderlineStyleAttributeName] integerValue] != 0 ? @"yes" : @"no", @"yes"); same("and the hand", [d[NSCursorAttributeName] isEqual: [NSCursor pointingHandCursor]] ? @"yes" : @"no", @"yes");
    [[v textStorage] setAttributedString: [[NSAttributedString alloc] initWithString: @"HHHHHH" attributes: link]]; same("a link is drawn in the colour for links", seen(v), @"blue");
    [v setLinkTextAttributes: @{ NSForegroundColorAttributeName: [NSColor blueColor] }]; same("the program's own link colour is used", seen(v), @"blue");
    [v setLinkTextAttributes: @{}]; same("with none set the text's own colour stays", seen(v), @"red");
} return end(); }

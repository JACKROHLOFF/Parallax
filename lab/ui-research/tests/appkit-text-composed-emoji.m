// guest test: an emoji that is written with several characters (a skin tone, a flag, a family) is one picture, as wide as any other, in Core Text and in AppKit.
// Where the right answer comes from: Unicode Technical Standard 51 (sequences are shown as a single glyph where the font has one; Apple Color Emoji and Noto Color Emoji have all of these). To be checked on a Mac: that Core Text reports exactly one glyph for each.
// NEEDS WINDOWS: no. Needs a colour emoji font; without one it prints SKIP and leaves with 77.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#include <stdio.h>
static int checks, failures;
static void same(const char *name, NSString *got, NSString *want) {
    checks++;
    if (got == want || [got isEqualToString: want]) { printf("ok %s\n", name); return; }
    failures++; printf("FAIL %s: got %s, expected %s\n", name, [[got description] UTF8String] ?: "nil", [[want description] UTF8String]);
}
static int end(void) { printf("END %d checks, %d failures\n", checks, failures); return failures != 0; }
static NSAttributedString *text(NSString *s) { return [[NSAttributedString alloc] initWithString: s attributes: @{ NSFontAttributeName: [NSFont systemFontOfSize: 24] }]; }
static int glyphs(NSString *s, CGFloat *width, BOOL *missing) {
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef) text(s)); *width = CTLineGetTypographicBounds(line, NULL, NULL, NULL); *missing = NO; int seen = 0;
    for (id r in (__bridge NSArray *) CTLineGetGlyphRuns(line)) { CTRunRef run = (__bridge CTRunRef) r; CFIndex n = CTRunGetGlyphCount(run); CGGlyph g[n + 1]; CTRunGetGlyphs(run, CFRangeMake(0, 0), g); for (CFIndex i = 0; i < n; i++) { if (g[i] == 0) *missing = YES; if (g[i] != 0 && g[i] != 0xFFFF) seen++; } }
    CFRelease(line); return seen;
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    CGFloat one, w; BOOL missing; int n = glyphs(@"👍", &one, &missing);
    if (missing || n != 1 || one <= 0) { printf("SKIP no font with emoji\n"); return 77; }
    CGFloat plain = [text(@"👍") size].width;
    struct { const char *name; NSString *s; } list[] = { { "skin tone", @"👍🏽" }, { "flag", @"🇫🇷" }, { "family", @"👨‍👩‍👧" }, { "heart with its colour asked for", @"❤️" }, { "keycap", @"1️⃣" } };
    for (int i = 0; i < 5; i++) { char what[120]; n = glyphs(list[i].s, &w, &missing);
        snprintf(what, sizeof what, "%s: one picture in a line of Core Text", list[i].name); same(what, [NSString stringWithFormat: @"%d%@", n, missing ? @" and a missing one" : @""], @"1");
        snprintf(what, sizeof what, "%s: as wide as one in AppKit's text", list[i].name); CGFloat x = [text(list[i].s) size].width; same(what, fabs(x - plain) < plain * 0.35 ? @"yes" : [NSString stringWithFormat: @"%.1f, one is %.1f", x, plain], @"yes"); }
} return end(); }

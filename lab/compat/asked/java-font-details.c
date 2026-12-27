// What JavaRuntimeSupport's font functions answer exactly: the rendering styles for Java's hints as numbers and what is made of them, advances and boxes for a few fonts, sizes and transforms, and which font stands in for which characters.
// Build: xcrun clang -w -framework JavaRuntimeSupport -framework CoreText -framework CoreGraphics -framework CoreFoundation java-font-details.c
#include <CoreText/CoreText.h>
#include <JavaRuntimeSupport/JRSFont.h>
#include <stdio.h>
#include <sys/sysctl.h>
static void name(CTFontRef f, char *into, int size) { if (!f) { strlcpy(into, "NULL", size); return; } CFStringRef n = CTFontCopyPostScriptName(f); CFStringGetCString(n, into, size, kCFStringEncodingUTF8); CFRelease(n); }
int main(void) {
    char version[64] = "", build[64] = ""; size_t n = sizeof version; sysctlbyname("kern.osproductversion", version, &n, NULL, 0); n = sizeof build; sysctlbyname("kern.osversion", build, &n, NULL, 0);
    printf("macOS Version %s (Build %s)\n", version, build);
    for (int fm = 0; fm <= 3; fm++) for (int aa = 0; aa <= 8; aa++) {
        JRSFontRenderingStyle s = JRSFontGetRenderingStyleForHints(fm, aa), f = JRSFontAlignStyleForFractionalMeasurement(s), i = JRSFontAlignStyleForIntegerMeasurement(s);
        printf("hints %d %d: style 0x%x, fractional %d, smooth %d | for fractions 0x%x, fractional %d, smooth %d | for whole pixels 0x%x, fractional %d, smooth %d\n", fm, aa, s, JRSFontStyleUsesFractionalMetrics(s), JRSFontStyleIsAntialiased(s),
               f, JRSFontStyleUsesFractionalMetrics(f), JRSFontStyleIsAntialiased(f), i, JRSFontStyleUsesFractionalMetrics(i), JRSFontStyleIsAntialiased(i));
    }
    uint32_t p[16] = {0}; CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB(); CGContextRef c = CGBitmapContextCreate(p, 4, 4, 8, 16, space, kCGImageAlphaPremultipliedLast);
    JRSFontRenderingStyle fresh = JRSFontGetRenderingStyleForContext(c); printf("a new bitmap's style: 0x%x, fractional %d, smooth %d\n", fresh, JRSFontStyleUsesFractionalMetrics(fresh), JRSFontStyleIsAntialiased(fresh));
    for (int fm = 1; fm <= 2; fm++) for (int aa = 1; aa <= 4; aa++) { JRSFontRenderingStyle s = JRSFontGetRenderingStyleForHints(fm, aa); JRSFontSetRenderingStyleOnContext(c, s); printf("set to hints %d %d (0x%x), the context then has 0x%x\n", fm, aa, s, JRSFontGetRenderingStyleForContext(c)); }
    const UniChar text[] = {'W', 'i', ' ', 'g', 'A', '.'}; enum { COUNT = 6 };
    struct { const char *what; CGAffineTransform t; } drawn[] = {{"as it is", {1, 0, 0, 1, 0, 0}}, {"twice as large", {2, 0, 0, 2, 0, 0}}, {"half as large", {0.5, 0, 0, 0.5, 0, 0}}, {"turned a quarter", {0, 1, -1, 0, 0, 0}}, {"upside down", {1, 0, 0, -1, 0, 0}}, {"moved by 3.3 4.4", {1, 0, 0, 1, 3.3, 4.4}}};
    for (int k = 0; k < 3; k++) for (int z = 0; z < 2; z++) {
        CFStringRef names[] = {CFSTR("Helvetica"), CFSTR("Menlo-Regular"), CFSTR("TimesNewRomanPSMT")}; double sizes[] = {13, 12.5};
        CTFontRef font = CTFontCreateWithName(names[k], sizes[z], NULL); char called[128]; name(font, called, sizeof called); CGGlyph g[COUNT]; CTFontGetGlyphsForCharacters(font, text, g, COUNT);
        CGSize known[COUNT]; CGRect boxes[COUNT]; double sum = CTFontGetAdvancesForGlyphs(font, 0, g, known, COUNT); CGRect all = CTFontGetBoundingRectsForGlyphs(font, 0, g, boxes, COUNT);
        printf("== %s %g, Core Text: sum %.4f, box %.4f %.4f %.4f %.4f\n", called, sizes[z], sum, all.origin.x, all.origin.y, all.size.width, all.size.height);
        for (int i = 0; i < COUNT; i++) printf("   '%c' %.4f | %.4f %.4f %.4f %.4f\n", text[i], known[i].width, boxes[i].origin.x, boxes[i].origin.y, boxes[i].size.width, boxes[i].size.height);
        for (int d = 0; d < (z || k ? 2 : 6); d++) for (int fm = 1; fm <= 2; fm++) for (int aa = 1; aa <= 2; aa++) {
            JRSFontRenderingStyle s = JRSFontGetRenderingStyleForHints(fm, aa); CGSize a[COUNT]; CGRect b[COUNT];
            double whole = JRSFontGetAdvancesForGlyphsAndStyle(font, &drawn[d].t, s, g, COUNT, a); CGRect box = JRSFontGetBoundingBoxesForGlyphsAndStyle(font, &drawn[d].t, s, g, COUNT, b);
            printf("  %s, hints %d %d: answer %.4f, answer %.4f %.4f %.4f %.4f\n", drawn[d].what, fm, aa, whole, box.origin.x, box.origin.y, box.size.width, box.size.height);
            for (int i = 0; i < COUNT; i++) printf("     '%c' %.4f %.4f | %.4f %.4f %.4f %.4f\n", text[i], a[i].width, a[i].height, b[i].origin.x, b[i].origin.y, b[i].size.width, b[i].size.height);
        }
        CFRelease(font);
    }
    CTFontRef font = CTFontCreateWithName(CFSTR("Helvetica"), 13, NULL);
    struct { const char *what; UniChar u[4]; int n; } some[] = {{"no characters", {0}, 0}, {"W", {'W'}, 1}, {"a Japanese sign", {0x65E5}, 1}, {"Hebrew", {0x05D0}, 1}, {"Arabic", {0x0627}, 1}, {"a face", {0xD83D, 0xDE00}, 2}, {"half of a face", {0xD83D}, 1}, {"a private sign", {0xE123}, 1}, {"an unassigned sign", {0x0378}, 1}, {"W and a Japanese sign", {'W', 0x65E5}, 2}, {"a Japanese sign and W", {0x65E5, 'W'}, 2}};
    for (int i = 0; i < sizeof some / sizeof *some; i++) {
        CTFontRef other = JRSFontCreateFallbackFontForCharacters(font, some[i].n ? some[i].u : NULL, some[i].n); char called[128]; name(other, called, sizeof called); CGGlyph g[4] = {0}; bool has = other && some[i].n && CTFontGetGlyphsForCharacters(other, some[i].u, g, some[i].n);
        printf("stands in for %s: %s, size %g, the same object %d, equal %d, has them %d (%d %d)\n", some[i].what, called, other ? CTFontGetSize(other) : 0, other == font, other && CFEqual(other, font), has, g[0], g[1]);
    }
    return 0;
}

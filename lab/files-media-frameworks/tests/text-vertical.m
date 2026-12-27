// text-vertical.m: text from top to bottom: CTFont.h, CTFontGetVerticalTranslationsForGlyphs gives for each glyph the way from the horizontal origin to the vertical one: left by half its width, and down.
//   clang -o t text-vertical.m -framework Foundation -framework CoreText -framework CoreGraphics && ./t
#include "check.h"
#import <CoreText/CoreText.h>
int main(void) {
  @autoreleasepool {
    CTFontRef font = CTFontCreateWithName(CFSTR("Helvetica"), 100, NULL); UniChar c[2] = {'H', 'i'}; CGGlyph g[2]; expect(CTFontGetGlyphsForCharacters(font, c, g, 2), "glyphs", "none");
    CGSize wide[2], move[2] = {{7777, 7777}, {7777, 7777}}; CTFontGetAdvancesForGlyphs(font, kCTFontOrientationHorizontal, g, wide, 2); CTFontGetVerticalTranslationsForGlyphs(font, g, move, 2);
    for (int i = 0; i < 2; i++) { expect(move[i].width != 7777, i ? "i is answered" : "H is answered", "the memory was left as it was"); expect(fabs(move[i].width + wide[i].width / 2) < 1 && move[i].height < 0, i ? "i goes left by half and down" : "H goes left by half and down", "got %.1f,%.1f with a width of %.1f", move[i].width, move[i].height, wide[i].width); }
    CFRelease(font);
  }
  return finish();
}

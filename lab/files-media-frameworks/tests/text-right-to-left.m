// text-right-to-left.m: Core Text lays out Hebrew and Arabic from right to left. CTRun.h: kCTRunStatusRightToLeft; CTLine.h: CTLineGetOffsetForStringIndex; the order itself is Unicode's (UAX 9).
// clang -framework CoreText -framework Foundation text-right-to-left.m
#import <CoreText/CoreText.h>
#include "check.h"
static CTLineRef line(NSString *s) { CTFontRef f = CTFontCreateWithName(CFSTR("Helvetica"), 24, NULL); return CTLineCreateWithAttributedString((CFAttributedStringRef) [[NSAttributedString alloc] initWithString: s attributes: [NSDictionary dictionaryWithObject: (id) f forKey: (id) kCTFontAttributeName]]); }
static CTRunStatus status(CTLineRef l, CFIndex at) { for (id r in (NSArray *) CTLineGetGlyphRuns(l)) { CFRange g = CTRunGetStringRange((CTRunRef) r); if (at >= g.location && at < g.location + g.length) return CTRunGetStatus((CTRunRef) r); } return ~0u; }
int main(void) { @autoreleasepool {
  CTLineRef l = line(@"\u05D0\u05D1\u05D2"); double width = CTLineGetTypographicBounds(l, NULL, NULL, NULL), start = CTLineGetOffsetForStringIndex(l, 0, NULL), last = CTLineGetOffsetForStringIndex(l, 2, NULL);
  expect(width > 10, "Hebrew has a width", "%.1f", width); expect(status(l, 0) & kCTRunStatusRightToLeft, "its run says right to left", "status %u", status(l, 0)); expect(start > last && start > width * 0.8, "it begins on the right", "offset 0 at %.1f, offset 2 at %.1f of %.1f", start, last, width);
  l = line(@"ab \u05D0\u05D1\u05D2 cd"); double x3 = CTLineGetOffsetForStringIndex(l, 4, NULL), x5 = CTLineGetOffsetForStringIndex(l, 5, NULL), c = CTLineGetOffsetForStringIndex(l, 8, NULL);
  expect(x3 > x5, "between Latin words its letters run leftwards", "letter 4 at %.1f, letter 5 at %.1f", x3, x5); expect(c > x3, "and the Latin word after it stands right of it", "%.1f, expected more than %.1f", c, x3); expect(!(status(l, 0) & kCTRunStatusRightToLeft), "Latin stays left to right", "status %u", status(l, 0));
  l = line(@"\u0628\u0628\u0628"); double alone = CTLineGetTypographicBounds(line(@"\u0628"), NULL, NULL, NULL), three = CTLineGetTypographicBounds(l, NULL, NULL, NULL); printf("note Arabic: one beh %.1f, three joined %.1f (joined letters are narrower than three alone: %s)\n", alone, three, three < 2.9 * alone ? "yes" : "no");
  expect(status(l, 0) & kCTRunStatusRightToLeft, "Arabic says right to left", "status %u", status(l, 0)); return finish();
} }

// methods-that-pretend.m: four methods written by the factory from what macOS answered once. Each is used here the way a program uses it, with everything it needs. Asked is whether it does its work, not whether it exists.
//   clang -o t methods-that-pretend.m -framework Cocoa && ./t
#include "person.h"
@interface NSObject (Bar) - (void) registerClass: (Class) c forItemIdentifier: (NSString *) i; @end
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; [d begin: @"one two three\nfour"]; NSLayoutManager *l = [t layoutManager]; NSTextContainer *c = [t textContainer]; [l ensureLayoutForTextContainer: c]; SEL s;
  // CONTROL: the layout is there and the older method gives its rectangles
  NSUInteger n = 0; NSRange g = [l glyphRangeForCharacterRange: NSMakeRange(4, 3) actualCharacterRange: NULL]; NSRectArray a = [l rectArrayForGlyphRange: g withinSelectedGlyphRange: NSMakeRange(NSNotFound, 0) inTextContainer: c rectCount: &n]; expect(n == 1 && a[0].size.width > 5, "CONTROL the word has a rectangle", "%lu", (unsigned long)n);
  s = @selector(enumerateEnclosingRectsForGlyphRange:withinSelectedGlyphRange:inTextContainer:usingBlock:); __block int called = 0; __block NSRect box = NSZeroRect;
  if (![l respondsToSelector: s]) expect(NO, "boxes round a word", "no such method"); else { [l enumerateEnclosingRectsForGlyphRange: g withinSelectedGlyphRange: NSMakeRange(NSNotFound, 0) inTextContainer: c usingBlock: ^(NSRect r, BOOL *stop) { called++; box = r; }]; expect(called == 1 && box.size.width > 5, "boxes round a word are told", "told %d times", called); }
  Class scrub = NSClassFromString(@"NSScrubber"); if (!scrub) expect(NO, "a scrubber", "no such class"); else { id v = [[scrub alloc] initWithFrame: NSMakeRect(0, 0, 200, 30)]; NSString *said = nil; @try { [v registerClass: NSClassFromString(@"NSScrubberTextItemView") forItemIdentifier: @"x"]; } @catch (NSException *e) { said = [e reason]; } expect(said == nil, "a scrubber takes its item class", "raised: %s", [said UTF8String]); }
} return finish(); }

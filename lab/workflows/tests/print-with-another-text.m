// print-with-another-text.m: the way Apple's TextEdit sample makes the view it prints: a new text view, its own storage given up, the document's storage put in ("since later release of the printing view will release the text storage as well").
// Darling's view went on with its own empty text, so the page was empty and the text was released once too often.
// The new view's first storage must go exactly once, the document's must stay as long as the document has it.
//   clang -o t print-with-another-text.m -framework Cocoa && ./t
#include "person.h"
#import <objc/runtime.h>
static int gone[2];
@interface Mark : NSObject { @public int n; } @end
@implementation Mark - (void) dealloc { gone[n]++; [super dealloc]; } @end
static void mark(id o, int n) { static char k; Mark *m = [Mark new]; m->n = n; objc_setAssociatedObject(o, &k, m, OBJC_ASSOCIATION_RETAIN); [m release]; }
int main(void) { @autoreleasepool { [NSApplication sharedApplication]; NSTextStorage *document = [[NSTextStorage alloc] initWithString: @"the words of the document"]; mark(document, 1); NSUInteger before = [document retainCount];
  @autoreleasepool { NSTextView *v = [[NSTextView alloc] init]; NSLayoutManager *l = [[[[v textContainer] layoutManager] retain] autorelease]; NSTextStorage *first = [l textStorage]; mark(first, 0);
    [first removeLayoutManager: l]; [first release]; [document addLayoutManager: l]; [document retain];
    is("the view shows the document", [[v textStorage] string], @"the words of the document"); expect([v textStorage] == document, "it is the document's own text", "another"); [v release]; }
  expect(gone[0] == 1, "the first storage is gone", "%d times", gone[0]); expect(gone[1] == 0, "the document's is there", "gone"); if (!gone[1]) { is("with its words", [document string], @"the words of the document"); printf("note %ld more hold on to it than before (0 where the view doesn't retain what is put in)\n", (long)([document retainCount] - before)); }
  // the plain cases stay right
  gone[0] = 0; @autoreleasepool { NSTextView *v = [[NSTextView alloc] init]; mark([v textStorage], 0); [v release]; } expect(gone[0] == 1, "an ordinary view takes its storage along", "%d", gone[0]);
  // a program that leaves the counting to the view, as one with ARC does
  gone[0] = gone[1] = 0; NSTextStorage *other = [[NSTextStorage alloc] initWithString: @"other"]; mark(other, 1);
  @autoreleasepool { NSTextView *v = [[NSTextView alloc] init]; NSLayoutManager *l = [v layoutManager]; mark([l textStorage], 0); [[l textStorage] removeLayoutManager: l]; [other addLayoutManager: l]; is("shown without counting", [v string], @"other"); [v release]; }
  expect(gone[1] == 0, "the other is there", "gone"); printf("note the first went %d times\n", gone[0]);
  @autoreleasepool { NSTextView *v = [[NSTextView alloc] init]; [[v textStorage] removeLayoutManager: [v layoutManager]]; expect([[v string] length] == 0, "a view without a text says so", "words"); [v setNeedsDisplay: YES]; [v release]; } expect(1, "and goes", "");
} return finish(); }

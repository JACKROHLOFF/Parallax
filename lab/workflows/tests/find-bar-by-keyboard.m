// find-bar-by-keyboard.m: finding and replacing in the bar over a text without the mouse: type the word, Tab, type the other, Replace All, and one Undo.
//   clang -o t find-bar-by-keyboard.m -framework Cocoa && ./t
#include "person.h"
static NSButton *button(NSView *v, NSString *title) { if ([v isKindOfClass: [NSButton class]] && [[(NSButton *)v title] isEqual: title] && ![v isHiddenOrHasHiddenAncestor]) return (NSButton *)v; for (NSView *s in [v subviews]) { NSButton *b = button(s, title); if (b) return b; } return nil; }
static BOOL inText(Desk *d) { return [d->window firstResponder] == d->text; }
int main(void) { @autoreleasepool { Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; [t setUsesFindBar: YES]; [t setIncrementalSearchingEnabled: NO]; [d->window makeKeyAndOrderFront: nil]; [d->window makeFirstResponder: t]; [d begin: @"one two one two"];
  NSMenuItem *i = [[[NSMenuItem alloc] initWithTitle: @"Find and Replace" action: @selector(performTextFinderAction:) keyEquivalent: @""] autorelease]; [i setTag: NSTextFinderActionShowReplaceInterface]; [NSApp sendAction: [i action] to: nil from: i]; [d rest]; expect(!inText(d), "the bar has the keys", "the text has");
  [d type: @"two"]; [d key: 48 text: @"\t" with: 0]; [d type: @"2"]; [d rest]; is("the text isn't touched by it", [t string], @"one two one two");
  NSButton *b = button([d->window contentView], @"Replace All") ?: button([d->window contentView], @"All"); expect(b != nil, "a button for all", "none"); [b performClick: nil]; [d rest]; is("all are replaced", [t string], @"one 2 one 2");
  [d->undo undo]; is("one Undo brings all back", [t string], @"one two one two");
} return finish(); }

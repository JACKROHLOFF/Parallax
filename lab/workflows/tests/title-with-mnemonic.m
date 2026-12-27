// title-with-mnemonic.m: a title given with a mnemonic is the title, without the mark.
//   clang -o t title-with-mnemonic.m -framework Cocoa && ./t
#include "person.h"
static NSMenuItem *add(NSMenu *m, NSString *t, SEL a) { NSMenuItem *i = [[[NSMenuItem alloc] initWithTitle: t action: a keyEquivalent: @""] autorelease]; [m addItem: i]; return i; }
int main(void) { @autoreleasepool {
  Desk *d = [Desk desk]; NSTextView *t = [d textWithUndo: YES]; [t setRichText: YES]; NSMenu *bar = [[NSMenu alloc] initWithTitle: @""], *m = [[NSMenu alloc] initWithTitle: @"Edit"]; [[bar addItemWithTitle: @"Edit" action: NULL keyEquivalent: @""] setSubmenu: m]; [NSApp setMainMenu: bar]; NSMenuItem *u = add(m, @"Undo", @selector(undo:)), *r = add(m, @"Redo", @selector(redo:)); void (^press)(NSMenuItem *) = ^(NSMenuItem *i) { [[i menu] update]; [[i menu] performActionForItemAtIndex: [[i menu] indexOfItem: i]]; [d rest]; [[i menu] update]; };
  NSMenuItem *w = add(m, @"Wrap to Page", @selector(rest)); [w setTitleWithMnemonic: @"&Wrap to Window"]; is("a title with a mnemonic", [w title], @"Wrap to Window"); [w setTitleWithMnemonic: @"R&&D"]; is("and with a real &", [w title], @"R&D");
} return finish(); }

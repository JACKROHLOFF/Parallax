// person.h: a person at the desk: a window, keys and mouse as real events through NSApplication, menu commands through the responder chain. Nothing here calls a view's own methods to do the work, so what passes would have worked by hand.
#include "check.h"
#import <Cocoa/Cocoa.h>
static inline void is(const char *name, NSString *got, NSString *want) { expect(got == want || [got isEqual: want], name, "got \"%s\", expected \"%s\"", [[got stringByReplacingOccurrencesOfString: @"\n" withString: @"\\n"] UTF8String] ?: "nil", [[want stringByReplacingOccurrencesOfString: @"\n" withString: @"\\n"] UTF8String]); }
@interface Desk : NSObject <NSWindowDelegate> { @public NSWindow *window; NSUndoManager *undo; NSTextView *text; }
+ (Desk *) desk; - (NSTextView *) textWithUndo: (BOOL) yes; - (void) begin: (NSString *) s; - (void) type: (NSString *) s; - (void) key: (unsigned short) code text: (NSString *) s with: (NSUInteger) flags;
- (BOOL) menu: (SEL) action; - (void) undoAll; - (void) redoAll; - (void) rest; - (void) mouse: (NSEventType) type at: (NSPoint) p clicks: (int) n with: (NSUInteger) flags; - (void) drag: (NSPoint) from to: (NSPoint) to; - (NSPoint) placeOf: (NSUInteger) character;
@end
@implementation Desk
+ (Desk *) desk {
  Desk *d = [Desk new]; [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching]; d->undo = [NSUndoManager new];
  d->window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 200, 500, 300) styleMask: NSTitledWindowMask | NSResizableWindowMask backing: NSBackingStoreBuffered defer: NO]; [d->window setReleasedWhenClosed: NO]; [d->window setDelegate: d]; [d->window makeKeyAndOrderFront: nil]; [NSApp activateIgnoringOtherApps: YES]; [d rest]; return d;
}
- (NSUndoManager *) windowWillReturnUndoManager: (NSWindow *) w { return undo; }
- (NSTextView *) textWithUndo: (BOOL) yes { NSScrollView *s = [[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 500, 300)]; text = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 480, 300)]; [text setAllowsUndo: yes]; [text setRichText: NO]; [text setFont: [NSFont fontWithName: @"Helvetica" size: 14]]; [s setDocumentView: text]; [[window contentView] addSubview: s]; [window makeFirstResponder: text]; [self rest]; return text; }
- (void) rest { for (int i = 0; i < 50; i++) { NSEvent *e = [NSApp nextEventMatchingMask: NSAnyEventMask untilDate: [NSDate dateWithTimeIntervalSinceNow: i ? 0 : 0.005] inMode: NSDefaultRunLoopMode dequeue: YES]; if (!e) break; [NSApp sendEvent: e]; } }
- (void) begin: (NSString *) s { [text setString: s]; [self rest]; [undo removeAllActions]; [text setSelectedRange: NSMakeRange([s length], 0)]; }
- (void) key: (unsigned short) code text: (NSString *) s with: (NSUInteger) flags {
  for (int up = 0; up < 2; up++) [NSApp postEvent: [NSEvent keyEventWithType: up ? NSKeyUp : NSKeyDown location: NSZeroPoint modifierFlags: flags timestamp: [[NSProcessInfo processInfo] systemUptime] windowNumber: [window windowNumber] context: nil characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: code] atStart: NO]; [self rest];
}
- (void) type: (NSString *) s { [s enumerateSubstringsInRange: NSMakeRange(0, [s length]) options: NSStringEnumerationByComposedCharacterSequences usingBlock: ^(NSString *c, NSRange r, NSRange e, BOOL *stop) { [self key: 0 text: c with: 0]; }]; }
// As a menu item does: it finds who answers, asks whether it may, and does nothing when it is grey. The window answers undo: and redo:.
- (BOOL) menu: (SEL) action { NSMenuItem *m = [[[NSMenuItem alloc] initWithTitle: @"-" action: action keyEquivalent: @""] autorelease]; id who = [NSApp targetForAction: action to: nil from: m]; BOOL y = who && !([who respondsToSelector: @selector(validateMenuItem:)] && ![who validateMenuItem: m]) && !([who respondsToSelector: @selector(validateUserInterfaceItem:)] && ![who respondsToSelector: @selector(validateMenuItem:)] && ![who validateUserInterfaceItem: m]); if (y) y = [NSApp sendAction: action to: who from: m]; [self rest]; return y; }
- (void) undoAll { for (int i = 0; i < 30 && [undo canUndo]; i++) [self menu: @selector(undo:)]; }
- (void) redoAll { for (int i = 0; i < 30 && [undo canRedo]; i++) [self menu: @selector(redo:)]; }
- (void) mouse: (NSEventType) type at: (NSPoint) p clicks: (int) n with: (NSUInteger) flags { [NSApp postEvent: [NSEvent mouseEventWithType: type location: p modifierFlags: flags timestamp: [[NSProcessInfo processInfo] systemUptime] windowNumber: [window windowNumber] context: nil eventNumber: 0 clickCount: n pressure: type == NSLeftMouseUp ? 0 : 1] atStart: NO]; }
- (void) drag: (NSPoint) from to: (NSPoint) to { [self mouse: NSLeftMouseDown at: from clicks: 1 with: 0]; for (int i = 1; i <= 8; i++) [self mouse: NSLeftMouseDragged at: NSMakePoint(from.x + (to.x - from.x) * i / 8, from.y + (to.y - from.y) * i / 8) clicks: 1 with: 0]; [self mouse: NSLeftMouseUp at: to clicks: 1 with: 0]; [self rest]; }
- (NSPoint) placeOf: (NSUInteger) character { // in the window, the left edge of a character, at half its height
  NSLayoutManager *l = [text layoutManager]; NSUInteger g = [l glyphIndexForCharacterAtIndex: character]; NSRect line = [l lineFragmentRectForGlyphAtIndex: g effectiveRange: NULL]; NSPoint p = [l locationForGlyphAtIndex: g], o = [text textContainerOrigin]; return [text convertPoint: NSMakePoint(o.x + NSMinX(line) + p.x, o.y + NSMidY(line)) toView: nil];
}
@end

// document-second-thoughts.m: a document of the usual kind (readFromData:ofType:error:) is changed and then taken back to what was saved: the words are there again, it isn't changed, and Undo doesn't work on words that are gone.
//   clang -o t document-second-thoughts.m -framework Cocoa && ./t
#include "person.h"
@interface Note : NSDocument { @public NSMutableString *words; } @end
@implementation Note
- (id) init { if ((self = [super init])) words = [NSMutableString new]; return self; }
- (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { [words setString: [[[NSString alloc] initWithData: d encoding: NSUTF8StringEncoding] autorelease]]; return YES; }
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { return [words dataUsingEncoding: NSUTF8StringEncoding]; }
- (void) change: (NSString *) s { [[self undoManager] registerUndoWithTarget: self selector: @selector(change:) object: [[words copy] autorelease]]; [words setString: s]; }
@end
static NSButton *button(NSView *v, NSString *title) { if ([v isKindOfClass: [NSButton class]] && [[(NSButton *)v title] hasPrefix: title]) return (NSButton *)v; for (NSView *s in [v subviews]) { NSButton *b = button(s, title); if (b) return b; } return nil; }
static BOOL asked; // the question holds the program until it is answered, so the answer comes from a timer
static void answer(NSString *title) { asked = NO; __block int n = 0; NSTimer *t = [NSTimer timerWithTimeInterval: 0.1 repeats: YES block: ^(NSTimer *x) { NSWindow *w = [NSApp modalWindow]; if (!w) for (NSWindow *y in [NSApp windows]) if ([y attachedSheet]) w = [y attachedSheet]; if (w || ++n > 30) [x invalidate]; if (w) { asked = YES; [button([w contentView], title) performClick: nil]; } }]; [[NSRunLoop mainRunLoop] addTimer: t forMode: NSDefaultRunLoopMode]; [[NSRunLoop mainRunLoop] addTimer: t forMode: NSModalPanelRunLoopMode]; }
int main(void) { @autoreleasepool { [Desk desk]; NSString *p = [scratch() stringByAppendingPathComponent: @"Note.txt"]; [@"saved" writeToFile: p atomically: YES encoding: NSUTF8StringEncoding error: NULL];
  NSError *e = nil; Note *n = [[Note alloc] initWithContentsOfURL: [NSURL fileURLWithPath: p] ofType: @"public.plain-text" error: &e]; expect(n != nil, "opens", "%s", [[e description] UTF8String]); if (!n) return finish();
  [n change: @"wrong"]; waitFor(0.1, ^BOOL { return NO; }); expect([n isDocumentEdited], "a change is noticed", "not");
  answer(@"Cancel"); [n revertDocumentToSaved: nil]; waitFor(0.5, ^BOOL { return asked; }); is("Cancel leaves the words", n->words, @"wrong");
  answer(@"Revert"); [n revertDocumentToSaved: nil]; waitFor(1, ^BOOL { return [n->words isEqual: @"saved"]; }); expect(asked, "it asks first", "no question"); is("Revert brings back what was saved", n->words, @"saved"); expect(![n isDocumentEdited], "it isn't changed then", "changed");
  expect(![[n undoManager] canUndo], "what was done to the words that are gone can't be undone", "Undo is offered"); [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
} return finish(); }

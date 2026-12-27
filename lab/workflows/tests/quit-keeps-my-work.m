// quit-keeps-my-work.m: a small document app that isn't TextEdit. Words are typed after a save, and then the window is closed, the app is quit, or another document is worked in. Each way in a process of its own; the parent reads the files afterwards, so nobody believes the app.
//   clang -o t quit-keeps-my-work.m -framework Cocoa && ./t
#include "person.h"
#include <spawn.h>
#include <sys/wait.h>
extern char **environ;
static BOOL itself; static int questions;
@interface Page : NSDocument { @public NSTextView *text; NSString *words; } @end
@implementation Page
+ (BOOL) autosavesInPlace { return itself; }
+ (NSArray *) readableTypes { return @[ @"public.plain-text" ]; } + (NSArray *) writableTypes { return @[ @"public.plain-text" ]; }
- (void) makeWindowControllers { NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 400, 200) styleMask: NSTitledWindowMask | NSClosableWindowMask backing: NSBackingStoreBuffered defer: NO]; text = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 200)]; [text setAllowsUndo: YES]; [text setString: words ?: @""]; [[w contentView] addSubview: text]; NSWindowController *c = [[[NSWindowController alloc] initWithWindow: w] autorelease]; [self addWindowController: c]; [w setInitialFirstResponder: text]; }
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { [text breakUndoCoalescing]; /* the app's part, as NSTextView documents: or what is typed on joins a step that is saved */ return [[text string] dataUsingEncoding: NSUTF8StringEncoding]; }
- (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { words = [[NSString alloc] initWithData: d encoding: NSUTF8StringEncoding]; return YES; }
@end
static NSButton *button(NSView *v, NSString *title) { if ([v isKindOfClass: [NSButton class]] && [[(NSButton *)v title] hasPrefix: title]) return (NSButton *)v; for (NSView *s in [v subviews]) { NSButton *b = button(s, title); if (b) return b; } return nil; }
static void yes(void) { // whoever asks gets "Save"
  NSTimer *t = [NSTimer timerWithTimeInterval: 0.1 repeats: YES block: ^(NSTimer *x) { NSMutableArray *a = [NSMutableArray array]; if ([NSApp modalWindow]) [a addObject: [NSApp modalWindow]]; for (NSWindow *w in [NSApp windows]) if ([w attachedSheet]) [a addObject: [w attachedSheet]]; for (NSWindow *w in a) { NSButton *b = button([w contentView], @"Save") ?: button([w contentView], @"Review") ?: button([w contentView], @"Yes"); if (b) { questions++; [b performClick: nil]; break; } } }];
  for (NSString *m in @[ NSDefaultRunLoopMode, NSModalPanelRunLoopMode, NSEventTrackingRunLoopMode ]) [[NSRunLoop mainRunLoop] addTimer: t forMode: m];
}
static void work(NSString *how, NSString *folder) { NSString *a = [folder stringByAppendingPathComponent: @"A.txt"], *b = [folder stringByAppendingPathComponent: @"B.txt"]; NSDocumentController *c = [NSDocumentController sharedDocumentController]; NSMutableArray *docs = [NSMutableArray array];
  for (NSString *p in @[ a, b ]) { NSError *e = nil; Page *d = [[Page alloc] initWithContentsOfURL: [NSURL fileURLWithPath: p] ofType: @"public.plain-text" error: &e]; if (!d) { printf("FAIL opens: %s\n", [[e description] UTF8String]); exit(3); } [c addDocument: d]; [d makeWindowControllers]; [d showWindows]; [docs addObject: d]; }
  Page *one = docs[0], *two = docs[1]; Desk *k = [[Desk alloc] init], *l = [[Desk alloc] init]; k->window = [one->text window]; l->window = [two->text window];
  [k->window makeKeyAndOrderFront: nil]; [k->window makeFirstResponder: one->text]; [one->text setSelectedRange: NSMakeRange([[one->text string] length], 0)]; [k type: @" saved"]; [k rest]; [one saveDocument: nil]; waitFor(1, ^BOOL { return ![one isDocumentEdited]; }); [k type: @" after"]; waitFor(0.1, ^BOOL { return NO; });
  if ([how isEqual: @"switch"]) { [l->window makeKeyAndOrderFront: nil]; [l->window makeFirstResponder: two->text]; [l type: @"other "]; waitFor(0.1, ^BOOL { return NO; }); [k->window makeKeyAndOrderFront: nil]; [k->window makeFirstResponder: one->text]; [k type: @" back"]; waitFor(0.1, ^BOOL { return NO; }); }
  printf("  %s: edited %d and %d\n", [how UTF8String], [one isDocumentEdited], [two isDocumentEdited]); fflush(stdout); yes(); atexit_b(^{ printf("  asked %d times\n", questions); fflush(stdout); });
  if ([how isEqual: @"close"]) { [k->window performClose: nil]; waitFor(1.5, ^BOOL { return NO; }); exit(0); }
  [NSApp terminate: nil]; waitFor(3, ^BOOL { return NO; }); printf("  still running after Quit\n"); exit(4); }
int main(int argc, char **argv) { @autoreleasepool {
  if (argc > 3) { itself = atoi(argv[2]); [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp finishLaunching]; work([NSString stringWithUTF8String: argv[1]], [NSString stringWithUTF8String: argv[3]]); return 5; }
  for (NSString *how in @[ @"close", @"quit", @"switch" ]) for (int s = 0; s < 2; s++) { NSString *f = [scratch() stringByAppendingPathComponent: [NSString stringWithFormat: @"%@%d", how, s]]; [[NSFileManager defaultManager] createDirectoryAtPath: f withIntermediateDirectories: YES attributes: nil error: NULL]; for (NSString *n in @[ @"A.txt", @"B.txt" ]) [@"text" writeToFile: [f stringByAppendingPathComponent: n] atomically: YES encoding: NSUTF8StringEncoding error: NULL];
    pid_t p; char *av[] = { argv[0], (char *)[how UTF8String], s ? "1" : "0", (char *)[f UTF8String], NULL }; int st = 0; if (posix_spawn(&p, argv[0], NULL, NULL, av, environ)) { expect(0, "starts", "not"); continue; } waitpid(p, &st, 0); BOOL sw = [how isEqual: @"switch"]; NSString *label = [NSString stringWithFormat: @"%@, %@", how, s ? @"saves by itself" : @"asks"];
    expect(WIFEXITED(st) && WEXITSTATUS(st) == 0, [[label stringByAppendingString: @": ends well"] UTF8String], "status %x", st);
    is([label UTF8String], [NSString stringWithContentsOfFile: [f stringByAppendingPathComponent: @"A.txt"] encoding: NSUTF8StringEncoding error: NULL], sw ? @"text saved after back" : @"text saved after"); if (sw) is("and the other document", [NSString stringWithContentsOfFile: [f stringByAppendingPathComponent: @"B.txt"] encoding: NSUTF8StringEncoding error: NULL], @"textother "); }
  [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
} return finish(); }

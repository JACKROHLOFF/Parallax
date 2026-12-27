// intent.m: does a person get what they wanted? Rows of random steps with keys and mouse as real events, held against a small model of what a person expects to have afterwards.
// Not asked: whether calls are the same as on macOS. Asked: is the text there, is it all back after Undo, do the keys still go somewhere, is the setting kept, does the window say which file it shows, was it quick, did the picture change.
//   intent SCENE FIRST COUNT     COUNT rows of steps from the number FIRST on          intent SCENE = "STEP STEP ..."   just these steps (for making a failing row shorter)
//   PLANT=name plants a fault of that name first (plants below), to see whether the measure notices
// A line for each row: ok|known|FAIL <tab> scene <tab> number <tab> steps <tab> kind <tab> what a person would say <tab> slowest step in ms
// Without ARC, Cocoa only: clang -framework Cocoa intent.m, or parallel/bare/run.sh intent.m
#import <Cocoa/Cocoa.h>
#include <signal.h>
#import <objc/runtime.h>
#include <mach/mach_time.h>
#include <stdlib.h>
#include <string.h>

static NSWindow *win; static NSUndoManager *undo; static double slowest; static NSString *complaint;
static double now(void) { return [[NSProcessInfo processInfo] systemUptime]; }
// KIND names what went wrong whatever the words; KNOWN=kind,kind passes over those that are known already, so that what they hide comes to light. A row whose text or choice went a known wrong way ends there: the model can't follow.
static NSMutableArray *passed; static BOOL over; static const char *kindof;
static BOOL known(const char *k) { const char *all = getenv("KNOWN"); return all && [[[NSString stringWithUTF8String: all] componentsSeparatedByString: @","] containsObject: [NSString stringWithUTF8String: k]]; }
static void say(const char *kind, BOOL lost, NSString *f, ...) { if (complaint || over) return; if (known(kind)) { [passed addObject: [NSString stringWithUTF8String: kind]]; if (lost) over = YES; return; } kindof = kind; va_list a; va_start(a, f); complaint = [[NSString alloc] initWithFormat: f arguments: a]; va_end(a); }
static void rest(void) { for (int i = 0; i < 60; i++) { NSEvent *e = [NSApp nextEventMatchingMask: NSAnyEventMask untilDate: [NSDate dateWithTimeIntervalSinceNow: i ? 0 : 0.002] inMode: NSDefaultRunLoopMode dequeue: YES]; if (!e) break; [NSApp sendEvent: e]; } }
static void key(int code, NSString *s, NSUInteger flags) {
  double t = now();
  for (int up = 0; up < 2; up++) [NSApp postEvent: [NSEvent keyEventWithType: up ? NSKeyUp : NSKeyDown location: NSZeroPoint modifierFlags: flags timestamp: t windowNumber: [win windowNumber] context: nil characters: s charactersIgnoringModifiers: s isARepeat: NO keyCode: code] atStart: NO];
  rest(); t = (now() - t) * 1000; if (t > slowest) slowest = t;
}
static void arrow(int code, unichar c, NSUInteger flags) { key(code, [NSString stringWithCharacters: &c length: 1], flags | NSFunctionKeyMask | NSNumericPadKeyMask); }
static void type(NSString *s) { [s enumerateSubstringsInRange: NSMakeRange(0, [s length]) options: NSStringEnumerationByComposedCharacterSequences usingBlock: ^(NSString *c, NSRange r, NSRange e, BOOL *stop) { key(0, c, 0); }]; }
static void click(NSPoint p, NSUInteger flags) {
  double t = now();
  for (int up = 0; up < 2; up++) [NSApp postEvent: [NSEvent mouseEventWithType: up ? NSLeftMouseUp : NSLeftMouseDown location: p modifierFlags: flags timestamp: t windowNumber: [win windowNumber] context: nil eventNumber: 0 clickCount: 1 pressure: up ? 0 : 1] atStart: NO];
  rest(); t = (now() - t) * 1000; if (t > slowest) slowest = t;
}
static NSPoint middle(NSView *v) { return [v convertPoint: NSMakePoint(NSMidX([v bounds]), NSMidY([v bounds])) toView: nil]; }
// A menu item as a person meets it: found through the responder chain, asked whether it may, grey if not
static BOOL menu(SEL action, BOOL look) {
  NSMenuItem *m = [[[NSMenuItem alloc] initWithTitle: @"-" action: action keyEquivalent: @""] autorelease]; id who = [NSApp targetForAction: action to: nil from: m]; BOOL y = who != nil;
  if (y && [who respondsToSelector: @selector(validateMenuItem:)]) y = [who validateMenuItem: m]; else if (y && [who respondsToSelector: @selector(validateUserInterfaceItem:)]) y = [who validateUserInterfaceItem: m];
  if (y && !look) { [NSApp sendAction: action to: who from: m]; rest(); } return y;
}
static NSData *picture(NSView *v) { [v display]; NSBitmapImageRep *r = [v bitmapImageRepForCachingDisplayInRect: [v bounds]]; [v cacheDisplayInRect: [v bounds] toBitmapImageRep: r]; return [r bitmapData] ? [NSData dataWithBytes: [r bitmapData] length: [r bytesPerRow] * [r pixelsHigh]] : nil; }

@interface Owner : NSObject <NSWindowDelegate, NSTableViewDataSource, NSTableViewDelegate> { @public int pressed, cancelled; } @end
@implementation Owner
- (NSUndoManager *) windowWillReturnUndoManager: (NSWindow *) w { return undo; }
- (void) ok: (id) x { pressed++; } - (void) cancel: (id) x { cancelled++; }
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { return 9; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { return [NSString stringWithFormat: @"row %d", (int) r]; }
@end
static Owner *owner;
static void fresh(void) {
  if (win) { [win setDelegate: nil]; [win orderOut: nil]; [win close]; [win release]; }
  [undo release]; undo = [NSUndoManager new]; owner->pressed = owner->cancelled = 0;
  win = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 200, 420, 260) styleMask: NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask backing: NSBackingStoreBuffered defer: NO]; [win setReleasedWhenClosed: NO]; [win setDelegate: owner];
}
static void show(NSView *first) { [win makeKeyAndOrderFront: nil]; [NSApp activateIgnoringOtherApps: YES]; if (first) [win makeFirstResponder: first]; rest();
  static int once;  // macOS makes an application the active one a moment after it asks, and until then a click is lost
  if (!once++) for (NSDate *till = [NSDate dateWithTimeIntervalSinceNow: 1.0]; [till timeIntervalSinceNow] > 0;) { NSEvent *e = [NSApp nextEventMatchingMask: NSAnyEventMask untilDate: till inMode: NSDefaultRunLoopMode dequeue: YES]; if (e) [NSApp sendEvent: e]; } }
// Would the next key reach anybody? A view that is first responder but neither takes keys itself nor has an editor is a dead place.
static BOOL alive(void) {
  id r = [win firstResponder]; if (r == win || !r) return NO; if ([r isKindOfClass: [NSTextField class]] && ![(NSTextField *) r currentEditor]) return NO;
  return YES;
}

// ---- a text: what a person typed has to be there, all of it goes with Undo and comes back with Redo
#define BLOCKS "abcde XYZ,.é😀"
static void text(NSArray *steps) {
  fresh(); NSScrollView *s = [[[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 420, 260)] autorelease]; NSTextView *t = [[[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 400, 260)] autorelease];
  [t setRichText: NO]; [t setAllowsUndo: YES]; [t setFont: [NSFont fontWithName: @"Helvetica" size: 14]]; [s setDocumentView: t]; [[win contentView] addSubview: s]; show(t);
  NSString *start = @"one two\nthree"; if ([[steps firstObject] isEqual: @"empty"]) start = @""; [t setString: start]; rest();
  if (menu(@selector(undo:), YES)) say("undo-before-anything", NO, @"Undo is offered although nothing was done");
  NSMutableString *want = [NSMutableString stringWithString: start]; NSUInteger a = [start length], b = a; [t setSelectedRange: NSMakeRange(a, 0)]; NSString *board = nil; BOOL did = NO; // a: where the selection was begun, b: its moving end
  for (NSString *step in steps) {
    if (complaint || over) return; if ([step hasPrefix: @"s"] && a == 0 && b == [want length] && b) continue; /* from which end does it shrink after Select All? not known */ NSUInteger lo = MIN(a, b), hi = MAX(a, b); NSRange sel = NSMakeRange(lo, hi - lo); NSString *before = [[want copy] autorelease]; NSData *old = [step hasPrefix: @"t:"] ? picture(t) : nil;
    if ([step hasPrefix: @"t:"]) { NSString *x = [[step substringFromIndex: 2] stringByReplacingOccurrencesOfString: @"_" withString: @" "]; type(x); [want replaceCharactersInRange: sel withString: x]; a = b = lo + [x length]; }
    else if ([step isEqual: @"return"]) { key(36, @"\r", 0); [want replaceCharactersInRange: sel withString: @"\n"]; a = b = lo + 1; }
    else if ([step isEqual: @"back"]) { key(51, @"\x7f", 0); if (!sel.length && lo) sel = [want rangeOfComposedCharacterSequenceAtIndex: lo - 1]; [want deleteCharactersInRange: sel]; a = b = sel.location; }
    else if ([step isEqual: @"delete"]) { arrow(117, NSDeleteFunctionKey, 0); if (!sel.length && lo < [want length]) sel = [want rangeOfComposedCharacterSequenceAtIndex: lo]; [want deleteCharactersInRange: sel]; a = b = sel.location; }
    else if ([step hasSuffix: @"left"]) { BOOL more = [step hasPrefix: @"s"]; arrow(123, NSLeftArrowFunctionKey, more ? NSShiftKeyMask : 0); if (!more && sel.length) a = b = lo; else { if (b) b = [want rangeOfComposedCharacterSequenceAtIndex: b - 1].location; if (!more) a = b; } }
    else if ([step hasSuffix: @"right"]) { BOOL more = [step hasPrefix: @"s"]; arrow(124, NSRightArrowFunctionKey, more ? NSShiftKeyMask : 0); if (!more && sel.length) a = b = hi; else { if (b < [want length]) b = NSMaxRange([want rangeOfComposedCharacterSequenceAtIndex: b]); if (!more) a = b; } }
    else if ([step isEqual: @"all"]) { menu(@selector(selectAll:), NO); a = 0; b = [want length]; }
    else if ([step isEqual: @"copy"]) { BOOL y = menu(@selector(copy:), NO); if (y != (sel.length > 0)) say("copy-grey-or-not", NO, @"Copy is %@ with %d letters selected", y ? @"offered" : @"grey", (int) sel.length); if (sel.length) board = [want substringWithRange: sel]; }
    else if ([step isEqual: @"cut"]) { menu(@selector(cut:), NO); if (sel.length) { board = [want substringWithRange: sel]; [want deleteCharactersInRange: sel]; a = b = lo; } }
    else if ([step isEqual: @"paste"]) { if (board) { menu(@selector(paste:), NO); [want replaceCharactersInRange: sel withString: board]; a = b = lo + [board length]; } }
    else if ([step isEqual: @"twice"]) { menu(@selector(selectAll:), NO); menu(@selector(copy:), NO); arrow(124, NSRightArrowFunctionKey, 0); menu(@selector(paste:), NO); if ([want length]) { board = [[want copy] autorelease]; [want appendString: board]; } a = b = [want length]; } // copy all and paste it behind
    else if ([step isEqual: @"wait"]) { rest(); rest(); }
    if (![want isEqual: before]) did = YES;
    if (![[t string] isEqual: want]) say("text-wrong", YES, @"after \"%@\" the text says \"%@\" and should say \"%@\"", step, [t string], want);
    else if (!NSEqualRanges([t selectedRange], NSMakeRange(MIN(a, b), a > b ? a - b : b - a))) say("caret-wrong", YES, @"after \"%@\" the selection is %@ and should be {%d, %d}", step, NSStringFromRange([t selectedRange]), (int) MIN(a, b), (int) (a > b ? a - b : b - a));
    else if (old && [[step substringFromIndex: 2] stringByReplacingOccurrencesOfString: @"_" withString: @""].length && [old isEqual: picture(t)]) say("nothing-seen", NO, @"after \"%@\" nothing new is to be seen", step);
    else if (!alive()) say("keys-dead", YES, @"after \"%@\" the keys go nowhere", step);
  }
  if (complaint || over) return; NSString *end = [[want copy] autorelease];
  if (did && ![end isEqual: start] && !menu(@selector(undo:), YES)) say("undo-grey", YES, @"Undo is grey although the text was changed");
  for (int i = 0; i < 80 && menu(@selector(undo:), NO); i++); if (![[t string] isEqual: start]) say("undo-loses", YES, @"after undoing everything the text says \"%@\" and said \"%@\" at first", [t string], start);
  for (int i = 0; i < 80 && menu(@selector(redo:), NO); i++); if (![[t string] isEqual: end]) say("redo-loses", YES, @"after redoing everything the text says \"%@\" and said \"%@\"", [t string], end);
}

// ---- a form: fields, a default button and a cancel button
static void form(NSArray *steps) {
  fresh(); NSTextField *f[3]; NSMutableArray *want = [NSMutableArray arrayWithObjects: @"", @"", @"", nil];
  for (int i = 0; i < 3; i++) { f[i] = [[[(i == 2 ? [NSSearchField class] : [NSTextField class]) alloc] initWithFrame: NSMakeRect(20, 200 - 40 * i, 200, 24)] autorelease]; [f[i] setStringValue: @""]; [[win contentView] addSubview: f[i]]; }
  for (int i = 0; i < 3; i++) [f[i] setNextKeyView: f[(i + 1) % 3]];
  NSButton *ok = [[[NSButton alloc] initWithFrame: NSMakeRect(300, 20, 90, 30)] autorelease], *no = [[[NSButton alloc] initWithFrame: NSMakeRect(200, 20, 90, 30)] autorelease];
  [ok setTitle: @"OK"]; [ok setBezelStyle: NSRoundedBezelStyle]; [ok setKeyEquivalent: @"\r"]; [ok setTarget: owner]; [ok setAction: @selector(ok:)]; [no setTitle: @"Cancel"]; [no setBezelStyle: NSRoundedBezelStyle]; [no setKeyEquivalent: @"\e"]; [no setTarget: owner]; [no setAction: @selector(cancel:)];
  [[win contentView] addSubview: ok]; [[win contentView] addSubview: no]; [win setInitialFirstResponder: f[0]]; show(f[0]); int at = 0; BOOL whole = YES; // whole: everything in the field is selected, so the next letter replaces it
  for (NSString *step in steps) {
    if (complaint || over) return; int was = owner->pressed, gone = owner->cancelled;
    if ([step hasPrefix: @"t:"]) { NSString *x = [step substringFromIndex: 2]; type(x); [want replaceObjectAtIndex: at withObject: whole ? x : [[want objectAtIndex: at] stringByAppendingString: x]]; whole = NO; }
    else if ([step isEqual: @"tab"]) { key(48, @"\t", 0); at = (at + 1) % 3; whole = YES; }
    else if ([step isEqual: @"backtab"]) { key(48, @"\x19", NSShiftKeyMask); at = (at + 2) % 3; whole = YES; }
    else if ([step hasPrefix: @"click"]) { at = [[step substringFromIndex: 5] intValue]; click(middle(f[at]), 0); arrow(124, NSRightArrowFunctionKey, NSCommandKeyMask); whole = NO; if ([[f[at] currentEditor] selectedRange].length) say("form-caret", NO, @"after a click and Command-Right letters are still selected"); }
    else if ([step isEqual: @"return"]) { key(36, @"\r", 0); whole = YES; if (at < 2 && owner->pressed != was + 1) say("return-not-ok", NO, @"Return didn't press the OK button"); }
    else if ([step isEqual: @"escape"]) { key(53, @"\e", 0); if (at == 2) { if ([[want objectAtIndex: 2] length]) { [want replaceObjectAtIndex: 2 withObject: @""]; } whole = NO; } else if (owner->cancelled != gone + 1) say("escape-not-cancel", NO, @"Escape didn't press the Cancel button"); }
    if (complaint || over) return;
    if (!alive()) say("keys-dead", YES, @"after \"%@\" the keys go nowhere", step);
    for (int i = 0; i < 3 && !complaint; i++) { NSString *is = [f[i] currentEditor] ? [[f[i] currentEditor] string] : [f[i] stringValue]; if (![is isEqual: [want objectAtIndex: i]]) say([step isEqual: @"escape"] ? "search-kept-by-escape" : "form-text-wrong", YES, @"after \"%@\" field %d says \"%@\" and should say \"%@\"", step, i, is, [want objectAtIndex: i]); }
    if (!complaint && ![f[at] currentEditor]) say("form-focus-wrong", YES, @"after \"%@\" field %d doesn't have the keys", step, at);
  }
}

// ---- a list: what is chosen is chosen, and only that
static NSString *rows(NSIndexSet *s) { NSMutableArray *a = [NSMutableArray array]; [s enumerateIndexesUsingBlock: ^(NSUInteger i, BOOL *stop) { [a addObject: [NSString stringWithFormat: @"%d", (int) i]]; }]; return [NSString stringWithFormat: @"(%@)", [a componentsJoinedByString: @" "]]; }
static void list(NSArray *steps) {
  fresh(); NSScrollView *s = [[[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 420, 260)] autorelease]; NSTableView *t = [[[NSTableView alloc] initWithFrame: NSMakeRect(0, 0, 400, 260)] autorelease]; NSTableColumn *c = [[[NSTableColumn alloc] initWithIdentifier: @"a"] autorelease];
  [c setWidth: 300]; [c setEditable: NO]; [t addTableColumn: c]; [t setAllowsMultipleSelection: YES]; [t setDataSource: owner]; [t setDelegate: owner]; [s setDocumentView: t]; [[win contentView] addSubview: s]; [t reloadData]; show(t);
  NSMutableIndexSet *want = [NSMutableIndexSet indexSet]; int from = -1, last = -1; // from: where a range begins
  for (NSString *step in steps) {
    if (complaint || over) return; int r = [[step substringFromIndex: [step length] - 1] intValue]; NSData *old = picture(t); NSIndexSet *before = [[want copy] autorelease]; NSRect box = [t rectOfRow: r]; NSPoint p = [t convertPoint: NSMakePoint(30, NSMidY(box)) toView: nil];
    if ([step hasPrefix: @"click"]) { click(p, 0); [want removeAllIndexes]; [want addIndex: r]; from = last = r; }
    else if ([step hasPrefix: @"add"]) { click(p, NSCommandKeyMask); if ([want containsIndex: r]) { [want removeIndex: r]; from = -1; } else { [want addIndex: r]; from = -1; } last = -1; }
    else if ([step hasPrefix: @"to"]) { if (from < 0) continue; click(p, NSShiftKeyMask); [want removeAllIndexes]; [want addIndexesInRange: NSMakeRange(MIN(from, r), abs(from - r) + 1)]; last = -1; }
    else if ([step isEqual: @"down"] || [step isEqual: @"up"]) { BOOL d = [step isEqual: @"down"]; if (last < 0) continue; arrow(d ? 125 : 126, d ? NSDownArrowFunctionKey : NSUpArrowFunctionKey, 0); last = d ? MIN(8, last + 1) : MAX(0, last - 1); [want removeAllIndexes]; [want addIndex: last]; from = last; }
    else if ([step isEqual: @"all"]) { menu(@selector(selectAll:), NO); [want addIndexesInRange: NSMakeRange(0, 9)]; from = last = -1; }
    if (![[t selectedRowIndexes] isEqual: want]) say([step hasPrefix: @"add"] ? "command-click-wrong" : [step hasPrefix: @"to"] ? "shift-click-wrong" : "list-choice-wrong", YES, @"after \"%@\" the rows %@ are chosen and should be %@", step, rows([t selectedRowIndexes]), rows(want));
    else if (![before isEqual: want] && [old isEqual: picture(t)]) say("nothing-seen", NO, @"after \"%@\" nothing new is to be seen", step);
    else if (!alive()) say("keys-dead", YES, @"after \"%@\" the keys go nowhere", step);
  }
}

// ---- settings: a tick, a choice, a slider, a text, tied to the user's defaults; they have to be there for the next start
static void settings(NSArray *steps) {
  fresh(); NSUserDefaults *d = [NSUserDefaults standardUserDefaults]; NSUserDefaultsController *all = [NSUserDefaultsController sharedUserDefaultsController]; for (NSString *k in @[@"tick", @"choice", @"name"]) [d removeObjectForKey: k]; [d synchronize];
  NSButton *tick = [[[NSButton alloc] initWithFrame: NSMakeRect(20, 200, 200, 24)] autorelease]; [tick setButtonType: NSSwitchButton]; [tick setTitle: @"Tick"]; [tick bind: @"value" toObject: all withKeyPath: @"values.tick" options: nil];
  NSTextField *name = [[[NSTextField alloc] initWithFrame: NSMakeRect(20, 160, 200, 24)] autorelease], *other = [[[NSTextField alloc] initWithFrame: NSMakeRect(20, 120, 200, 24)] autorelease]; [name bind: @"value" toObject: all withKeyPath: @"values.name" options: nil]; [name setNextKeyView: other]; [other setNextKeyView: name];
  [[win contentView] addSubview: tick]; [[win contentView] addSubview: name]; [[win contentView] addSubview: other]; show(other); BOOL on = NO; NSString *n = nil;
  for (NSString *step in steps) {
    if (complaint || over) break; NSData *old = picture(tick);
    if ([step isEqual: @"tick"]) { click([tick convertPoint: NSMakePoint(10, 12) toView: nil], 0); on = !on; if ([tick state] != (on ? NSOnState : NSOffState)) say("tick-wrong", YES, @"a click on the tick leaves it %@", on ? @"off" : @"on"); else if ([old isEqual: picture(tick)]) say("tick-not-seen", NO, @"the tick looks as before the click"); }
    else if ([step hasPrefix: @"t:"]) { n = [step substringFromIndex: 2]; click(middle(name), 0); menu(@selector(selectAll:), NO); type(n); key(48, @"\t", 0); }
    else if ([step isEqual: @"change"]) { on = !on; [d setBool: on forKey: @"tick"]; rest(); if ([tick state] != (on ? NSOnState : NSOffState)) say("tick-deaf", YES, @"the setting changed and the tick doesn't show it"); }
    else if ([step isEqual: @"reset"]) { for (NSString *k in @[@"tick", @"name"]) [d removeObjectForKey: k]; rest(); on = NO; n = nil; if ([tick state] == NSOnState || [[name stringValue] length]) say("reset-not-shown", YES, @"the settings went back to the start and the window still shows \"%@\" and a tick that is %@", [name stringValue], [tick state] ? @"on" : @"off"); }
    else if ([step isEqual: @"quit"] || [step isEqual: @"killed"]) { // another start of the program turns the tick and types a name, ends by itself or is killed half a second later; the next start has to show it
      on = !on; n = on ? @"Eve" : @"Kim"; rest(); [d synchronize]; NSString *said = nil;
      for (NSArray *a in @[@[@"settings-set", step, n], @[@"settings-show"]]) { NSTask *task = [[NSTask new] autorelease]; NSPipe *pipe = [NSPipe pipe]; [task setLaunchPath: [[NSBundle mainBundle] executablePath]]; [task setArguments: a]; [task setStandardOutput: pipe]; [task launch];
        said = [[[NSString alloc] initWithData: [[pipe fileHandleForReading] readDataToEndOfFile] encoding: NSUTF8StringEncoding] autorelease]; [task waitUntilExit]; }
      if (![said hasPrefix: @"shows"]) say("restart-fails", YES, @"the next start said \"%@\"", said); else if (![said isEqual: [NSString stringWithFormat: @"shows %d \"%@\"", on, n]]) say([step isEqual: @"quit"] ? "lost-by-quitting" : "lost-when-killed", YES, @"the next start %@ and should show %d \"%@\"", said, on, n);
      return; } // the window here belongs to a program that would have ended
    [d synchronize]; CFPreferencesAppSynchronize(kCFPreferencesCurrentApplication); id kept = [(id) CFPreferencesCopyAppValue(CFSTR("tick"), kCFPreferencesCurrentApplication) autorelease], word = [(id) CFPreferencesCopyAppValue(CFSTR("name"), kCFPreferencesCurrentApplication) autorelease];
    if ([kept boolValue] != on) say("setting-not-kept", YES, @"after \"%@\" the setting that is kept is %@ and should be %d", step, kept, on); if (n && ![n isEqual: word]) say("text-setting-not-kept", YES, @"after \"%@\" the name that is kept is \"%@\" and should be \"%@\"", step, word, n);
  }
  [win makeFirstResponder: nil]; [tick unbind: @"value"]; [name unbind: @"value"];
}

// Another start of the program: with a way to end, it changes both settings as a person does and ends that way; without, it says what its window shows
static int settingsAgain(const char *end, const char *n) {
  fresh(); NSUserDefaultsController *all = [NSUserDefaultsController sharedUserDefaultsController]; NSButton *tick = [[[NSButton alloc] initWithFrame: NSMakeRect(20, 200, 200, 24)] autorelease]; [tick setButtonType: NSSwitchButton]; [tick bind: @"value" toObject: all withKeyPath: @"values.tick" options: nil];
  NSTextField *name = [[[NSTextField alloc] initWithFrame: NSMakeRect(20, 160, 200, 24)] autorelease], *other = [[[NSTextField alloc] initWithFrame: NSMakeRect(20, 120, 200, 24)] autorelease]; [name bind: @"value" toObject: all withKeyPath: @"values.name" options: nil]; [name setNextKeyView: other]; [other setNextKeyView: name];
  [[win contentView] addSubview: tick]; [[win contentView] addSubview: name]; [[win contentView] addSubview: other]; show(other);
  if (!end) { printf("shows %d \"%s\"", (int) [tick state], [[name stringValue] UTF8String]); fflush(stdout); _exit(0); }
  click([tick convertPoint: NSMakePoint(10, 12) toView: nil], 0); click(middle(name), 0); menu(@selector(selectAll:), NO); type([NSString stringWithUTF8String: n]); key(48, @"\t", 0);
  if (!strcmp(end, "killed")) { for (int i = 0; i < 25; i++) { rest(); usleep(20000); } kill(getpid(), SIGKILL); } [NSApp terminate: nil]; return 1;
}

// ---- a document: open, change, save, revert, and what its window says
@interface Paper : NSDocument { @public NSTextView *view; NSString *loaded; } @end
@implementation Paper
- (void) makeWindowControllers {
  NSWindow *w = [[[NSWindow alloc] initWithContentRect: NSMakeRect(100, 200, 420, 260) styleMask: NSTitledWindowMask | NSClosableWindowMask backing: NSBackingStoreBuffered defer: NO] autorelease]; view = [[[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 420, 260)] autorelease]; [view setRichText: NO]; [view setAllowsUndo: YES]; [[w contentView] addSubview: view];
  NSWindowController *c = [[[NSWindowController alloc] initWithWindow: w] autorelease]; [self addWindowController: c]; if (loaded) [view setString: loaded];
}
- (BOOL) readFromData: (NSData *) d ofType: (NSString *) t error: (NSError **) e { loaded = [[NSString alloc] initWithData: d encoding: NSUTF8StringEncoding]; if (view) [view setString: loaded]; return YES; }
- (NSData *) dataOfType: (NSString *) t error: (NSError **) e { return [[view string] dataUsingEncoding: NSUTF8StringEncoding]; }
@end
static void document(NSArray *steps) {
  if (win) { [win setDelegate: nil]; [win orderOut: nil]; [win close]; [win release]; win = nil; }
  static int number; NSString *path = [NSTemporaryDirectory() stringByAppendingPathComponent: [NSString stringWithFormat: @"letter%d.txt", number++]], *disk = @"dear all"; NSURL *url = [NSURL fileURLWithPath: path]; [disk writeToFile: path atomically: YES encoding: NSUTF8StringEncoding error: NULL];
  NSError *e = nil; Paper *p = [[Paper alloc] initWithContentsOfURL: url ofType: @"public.plain-text" error: &e]; if (!p) { say("document-not-opened", YES, @"the file can't be opened"); return; }
  [p makeWindowControllers]; [p showWindows]; win = [[[[p windowControllers] firstObject] window] retain]; [win setReleasedWhenClosed: NO]; [NSApp activateIgnoringOtherApps: YES]; [win makeFirstResponder: p->view]; rest(); [p->view setSelectedRange: NSMakeRange([disk length], 0)]; NSString *want = disk; BOOL dirty = NO;
  if (menu(@selector(undo:), YES)) say("undo-after-opening", NO, @"Undo is offered in a document that was only opened"); if ([win isDocumentEdited]) say("changed-after-opening", NO, @"a document that was only opened counts as changed");
  for (NSString *step in steps) {
    if (complaint || over) break;
    if ([step hasPrefix: @"t:"]) { NSString *x = [step substringFromIndex: 2]; type(x); want = [want stringByAppendingString: x]; dirty = YES; }
    else if ([step isEqual: @"save"]) { __block BOOL over = NO; [p->view breakUndoCoalescing]; /* as TextEdit does */ [p saveToURL: url ofType: @"public.plain-text" forSaveOperation: NSSaveOperation completionHandler: ^(NSError *x) { over = YES; if (x) say("save-fails", YES, @"saving failed"); }]; for (int i = 0; i < 100 && !over; i++) { rest(); usleep(2000); } if (!over) say("save-never-ends", YES, @"saving never ends"); disk = want; dirty = NO; }
    else if ([step isEqual: @"revert"]) { if (![p revertToContentsOfURL: url ofType: @"public.plain-text" error: &e]) say("revert-fails", YES, @"reverting failed"); rest(); want = disk; dirty = NO; [p->view setSelectedRange: NSMakeRange([[p->view string] length], 0)]; }
    else if ([step isEqual: @"reopen"]) { if (dirty) continue; // with changes a person is asked; that is isDocumentEdited's to say, below
      [p close]; [p release]; rest(); [win release]; p = [[Paper alloc] initWithContentsOfURL: url ofType: @"public.plain-text" error: &e]; if (!p) { win = nil; say("document-not-opened", YES, @"the saved file can't be opened again"); return; }
      [p makeWindowControllers]; [p showWindows]; win = [[[[p windowControllers] firstObject] window] retain]; [win setReleasedWhenClosed: NO]; [win makeFirstResponder: p->view]; rest(); [p->view setSelectedRange: NSMakeRange([[p->view string] length], 0)]; want = disk; }
    else if ([step isEqual: @"undo"]) { NSString *was = [[[p->view string] copy] autorelease]; BOOL y = menu(@selector(undo:), NO); want = [[[p->view string] copy] autorelease]; if (y && [want isEqual: was]) say("undo-does-nothing", YES, @"Undo is offered and changes nothing"); if (![want hasPrefix: @"dear all"]) say("undo-past-file", YES, @"undoing goes past what was in the file: \"%@\"", want); dirty = ![want isEqual: disk]; [p->view setSelectedRange: NSMakeRange([want length], 0)]; }
    else if ([step isEqual: @"undoall"]) { for (int i = 0; i < 60 && menu(@selector(undo:), NO); i++); want = [[[p->view string] copy] autorelease]; if (![want hasPrefix: @"dear all"]) say("undo-past-file", YES, @"undoing goes past what was in the file: \"%@\"", want); dirty = ![want isEqual: disk]; [p->view setSelectedRange: NSMakeRange([want length], 0)]; }
    rest(); NSString *title = [win title], *file = [NSString stringWithContentsOfFile: path encoding: NSUTF8StringEncoding error: NULL];
    if (![[p->view string] isEqual: want]) say("document-text-wrong", YES, @"after \"%@\" the text says \"%@\" and should say \"%@\"", step, [p->view string], want);
    else if (![file isEqual: disk]) say("file-wrong", YES, @"after \"%@\" the file says \"%@\" and should say \"%@\"", step, file, disk);
    else if ([win isDocumentEdited] != dirty) say("edited-mark-wrong", NO, @"after \"%@\" the window says %@", step, dirty ? @"that nothing was changed" : @"that something was changed");
    else if (![title hasPrefix: [[path lastPathComponent] stringByDeletingPathExtension]]) say("title-wrong", NO, @"the window is called \"%@\" and not by its file", title);
    else if (![[[win representedURL] path] length]) say("window-without-file", NO, @"the window doesn't know its file");
  }
  [p updateChangeCount: NSChangeCleared]; [p close]; [p release]; rest();
}

// ---- faults to plant: each is one that a person notices
static BOOL on; static id none(id s, SEL c, ...) { return nil; }
static IMP was;
static void slow(id s, SEL c, id x) { usleep(150000); ((void (*)(id, SEL, id)) was)(s, c, x); }
static BOOL yes(id s, SEL c, id x) { return YES; } static BOOL no(id s, SEL c, id x) { return NO; }
static void capital(id s, SEL c, id x, NSRange r) { ((void (*)(id, SEL, id, NSRange)) was)(s, c, [x isKindOfClass: [NSString class]] ? [x uppercaseString] : x, r); }
static IMP wasOne; static void capitalOne(id s, SEL c, id x) { ((void (*)(id, SEL, id)) wasOne)(s, c, [x isKindOfClass: [NSString class]] ? [x uppercaseString] : x); }
static int keys; static void lossy(id s, SEL c, id e) { if (++keys % 9) ((void (*)(id, SEL, id)) was)(s, c, e); }
static void put(Class k, SEL s, void *f) { Method m = class_getInstanceMethod(k, s); if (!m) { printf("PLANT\tthere is no %s\n", sel_getName(s)); exit(3); } was = method_getImplementation(m); class_replaceMethod(k, s, (IMP) f, method_getTypeEncoding(m)); }
static void plant(const char *n) {
  struct { const char *name; Class k; SEL s; void *f; } p[] = {
    { "undo-lost", [NSUndoManager class], @selector(prepareWithInvocationTarget:), none }, { "undo-always-offered", [NSUndoManager class], @selector(canUndo), yes }, { "slow-keys", [NSTextView class], @selector(keyDown:), slow }, { "every-ninth-key-lost", [NSTextView class], @selector(keyDown:), lossy },
    { "wrong-letters", [NSTextView class], @selector(insertText:replacementRange:), capital }, { "text-not-drawn", [NSTextView class], @selector(drawRect:), none }, { "list-not-drawn", [NSTableView class], @selector(drawRect:), none }, { "tick-not-drawn", [NSButtonCell class], @selector(drawWithFrame:inView:), none },
    { "title-lost", [NSWindow class], @selector(setTitle:), none }, { "edited-mark-lost", [NSWindow class], @selector(setDocumentEdited:), none }, { "settings-not-kept", [NSUserDefaults class], @selector(setObject:forKey:), none }, { "copy-does-nothing", [NSTextView class], @selector(copy:), none },
    { "paste-grey", [NSTextView class], @selector(paste:), none }, { "tab-goes-nowhere", [NSWindow class], @selector(selectKeyViewFollowingView:), none }, { "button-deaf", [NSButton class], @selector(performKeyEquivalent:), no }, { "save-writes-nothing", [NSDocument class], @selector(writeToURL:ofType:forSaveOperation:originalContentsURL:error:), yes },
    { "arrow-dead-in-lists", [NSTableView class], @selector(keyDown:), none }, { "select-all-dead", [NSTextView class], @selector(selectAll:), none } };
  for (int i = 0; i < (int) (sizeof p / sizeof *p); i++) if (!strcmp(p[i].name, n)) { if (!strcmp(n, "wrong-letters")) { put([NSTextView class], @selector(insertText:), capitalOne); wasOne = was; } /* typing may take either way */ put(p[i].k, p[i].s, p[i].f); return; }
  for (int i = 0; i < (int) (sizeof p / sizeof *p); i++) printf("PLANT\t%s\n", p[i].name); exit(strcmp(n, "list") ? 3 : 0);
}

int main(int argc, char **argv) { @autoreleasepool {
  setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; owner = [Owner new]; passed = [NSMutableArray new]; [NSApp finishLaunching]; if (getenv("PLANT")) plant(getenv("PLANT"));
  if (argc > 1 && !strncmp(argv[1], "settings-s", 10)) return settingsAgain(argc > 3 ? argv[2] : NULL, argc > 3 ? argv[3] : NULL);
  if (argc < 4) { printf("usage: intent text|form|list|settings|document FIRST COUNT | SCENE = STEPS\n"); return 2; }
  struct { const char *name; void (*run)(NSArray *); const char *steps; int most; } scenes[] = {
    { "text", text, "t:a t:b_ t:Word t:é t:😀 t:x,y. return back back delete left left right right sleft sleft sright sright all copy cut paste paste twice wait", 12 }, { "form", form, "t:a t:bc t:Hi t:9 tab tab backtab click0 click1 click2 return return escape", 8 },
    { "list", list, "click0 click3 click5 click8 add1 add3 add6 to2 to5 to7 down down up up all", 7 }, { "settings", settings, "tick tick t:Ann t:Bo change reset quit killed", 5 }, { "document", document, "t:a t:b t:cd save save revert undoall undo reopen", 8 } };
  for (int k = 0; k < 5; k++) { if (strcmp(scenes[k].name, argv[1])) continue; NSArray *kinds = [[NSString stringWithUTF8String: scenes[k].steps] componentsSeparatedByString: @" "];
    BOOL given = !strcmp(argv[2], "="); int first = given ? 0 : atoi(argv[2]), count = given ? 1 : atoi(argv[3]);
    for (int n = first; n < first + count; n++) @autoreleasepool {
      NSMutableArray *steps = [NSMutableArray array]; if (given) { if (*argv[3]) [steps setArray: [[NSString stringWithUTF8String: argv[3]] componentsSeparatedByString: @" "]]; } else { unsigned short x[3] = { n, k, 7 }; int m = 1 + nrand48(x) % scenes[k].most; for (int i = 0; i < m; i++) [steps addObject: [kinds objectAtIndex: nrand48(x) % [kinds count]]]; }
      NSString *line = [steps componentsJoinedByString: @" "]; printf("BEGIN\t%s\t%d\t%s\n", scenes[k].name, n, [line UTF8String]); [complaint release]; complaint = nil; slowest = 0; over = NO; [passed removeAllObjects];
      @try { scenes[k].run(steps); } @catch (NSException *e) { say("exception", YES, @"the app stops with %@: %@", [e name], [e reason]); }
      if (!complaint && slowest > 100) say("slow", NO, @"a step took %d ms", (int) slowest);
      printf("%s\t%s\t%d\t%s\t%s\t%s\t%.0f\n", complaint ? "FAIL" : [passed count] ? "known" : "ok", scenes[k].name, n, [line UTF8String], complaint ? kindof : [[passed componentsJoinedByString: @","] UTF8String], complaint ? [[[complaint stringByReplacingOccurrencesOfString: @"\n" withString: @"\\n"] stringByReplacingOccurrencesOfString: @"\t" withString: @"\\t"] UTF8String] : "", slowest);
    } }
  fflush(stdout); _exit(0);
} }

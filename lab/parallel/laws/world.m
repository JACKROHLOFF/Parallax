// world.m: an app that does what apps do (windows, views, toolbars, tables, controllers) and writes down every method of its own that the system calls meanwhile. laws.py bare holds that against what genuine macOS did in recorded apps.
//   world SELECTORS    SELECTORS: a file with one method name per line: these are watched wherever a class of ours inherits them
// Lines: "CALL class method", then "class-of-ours<TAB>method" in the order in which they came first. Runs in parallel/bare and in any Darling or macOS (Intel).
#import <AppKit/AppKit.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static NSMutableSet *said; static BOOL listening; static id called;
static void heard(id who, SEL s) {
    if (!listening || !pthread_main_np()) return;
    listening = NO; char line[400]; snprintf(line, sizeof line, "%s\t%s\t%s", who == called ? "self" : "other", class_getName(object_getClass(who)), sel_getName(s)); NSString *t = [NSString stringWithUTF8String: line];
    if (![said containsObject: t]) { [said addObject: t]; printf("\t%s\n", line); fflush(stdout); }
    listening = YES;
}

// ---- watched methods: a class of ours takes each over, says so, and goes on to what it inherits, whatever its arguments are ----
IMP watched_to(id self, SEL s) {
    heard(self, s); Class c = object_getClass(self);
    while (c && strncmp(class_getName(c), "Our", 3)) c = class_getSuperclass(c);
    return class_getMethodImplementation(class_getSuperclass(c), s);
}
IMP watched_to_stret(id self, SEL s) {
    heard(self, s); Class c = object_getClass(self);
    while (c && strncmp(class_getName(c), "Our", 3)) c = class_getSuperclass(c);
    return class_getMethodImplementation_stret(class_getSuperclass(c), s);
}
#define DOOR(name, a, b, to) __asm__(".text\n.globl _" name "\n_" name ":\n push %rbp\n mov %rsp,%rbp\n sub $0xc0,%rsp\n mov %rdi,(%rsp)\n mov %rsi,8(%rsp)\n mov %rdx,16(%rsp)\n mov %rcx,24(%rsp)\n mov %r8,32(%rsp)\n mov %r9,40(%rsp)\n mov %rax,48(%rsp)\n" \
    " movups %xmm0,64(%rsp)\n movups %xmm1,80(%rsp)\n movups %xmm2,96(%rsp)\n movups %xmm3,112(%rsp)\n movups %xmm4,128(%rsp)\n movups %xmm5,144(%rsp)\n movups %xmm6,160(%rsp)\n movups %xmm7,176(%rsp)\n mov " a ",%rax\n mov " b ",%rsi\n mov %rax,%rdi\n call _" to "\n mov %rax,%r11\n" \
    " mov (%rsp),%rdi\n mov 8(%rsp),%rsi\n mov 16(%rsp),%rdx\n mov 24(%rsp),%rcx\n mov 32(%rsp),%r8\n mov 40(%rsp),%r9\n mov 48(%rsp),%rax\n movups 64(%rsp),%xmm0\n movups 80(%rsp),%xmm1\n movups 96(%rsp),%xmm2\n movups 112(%rsp),%xmm3\n movups 128(%rsp),%xmm4\n movups 144(%rsp),%xmm5\n movups 160(%rsp),%xmm6\n movups 176(%rsp),%xmm7\n leave\n jmp *%r11\n");
DOOR("watched", "%rdi", "%rsi", "watched_to")
DOOR("watched_stret", "%rsi", "%rdx", "watched_to_stret")
extern void watched(void), watched_stret(void);
static char **names; static int name_count;
static Class ours(Class base) {
    char n[200]; snprintf(n, sizeof n, "Our%s", class_getName(base)); Class c = objc_getClass(n); if (c) return c;
    c = objc_allocateClassPair(base, n, 0);
    for (int i = 0; i < name_count; i++) {
        SEL s = sel_registerName(names[i]); Method m = class_getInstanceMethod(base, s); if (!m) continue;
        const char *t = method_getTypeEncoding(m); NSUInteger size = 0; if (!t) continue; if (*t == '{') NSGetSizeAndAlignment(t, &size, NULL);
        class_addMethod(c, s, size > 16 ? (IMP) watched_stret : (IMP) watched, t);
    }
    objc_registerClassPair(c); return c;
}

// ---- whom the system asks and tells ----
@interface OurHelper : NSObject @end
@implementation OurHelper
#define TOLD(name) - (void) name: (id) x { heard(self, _cmd); }
#define YES_TO(name) - (BOOL) name: (id) x { heard(self, _cmd); return YES; }
TOLD(windowDidResize) TOLD(windowDidMove) TOLD(windowWillMove) TOLD(windowDidBecomeKey) TOLD(windowDidResignKey) TOLD(windowDidBecomeMain) TOLD(windowDidResignMain) TOLD(windowWillClose) TOLD(windowDidUpdate) TOLD(windowDidExpose) TOLD(windowWillMiniaturize)
TOLD(windowDidMiniaturize) TOLD(windowDidDeminiaturize) TOLD(windowDidChangeOcclusionState) TOLD(windowDidChangeScreen) TOLD(windowDidChangeBackingProperties) TOLD(windowWillBeginSheet) TOLD(windowDidEndSheet) TOLD(windowWillStartLiveResize) TOLD(windowDidEndLiveResize)
YES_TO(windowShouldClose)
- (NSRect) windowWillUseStandardFrame: (NSWindow *) w defaultFrame: (NSRect) f { heard(self, _cmd); return f; }
- (BOOL) windowShouldZoom: (NSWindow *) w toFrame: (NSRect) f { heard(self, _cmd); return YES; }
- (NSSize) windowWillResize: (NSWindow *) w toSize: (NSSize) s { heard(self, _cmd); return s; }
- (id) windowWillReturnFieldEditor: (NSWindow *) w toObject: (id) o { heard(self, _cmd); return nil; }
- (NSUndoManager *) windowWillReturnUndoManager: (NSWindow *) w { heard(self, _cmd); return nil; }
- (NSRect) window: (NSWindow *) w willPositionSheet: (NSWindow *) s usingRect: (NSRect) r { heard(self, _cmd); return r; }
- (void) window: (NSWindow *) w willEncodeRestorableState: (NSCoder *) c { heard(self, _cmd); }
// a toolbar
- (NSArray *) toolbarDefaultItemIdentifiers: (NSToolbar *) t { heard(self, _cmd); return @[ @"one", @"two" ]; }
- (NSArray *) toolbarAllowedItemIdentifiers: (NSToolbar *) t { heard(self, _cmd); return @[ @"one", @"two", @"three" ]; }
- (NSArray *) toolbarSelectableItemIdentifiers: (NSToolbar *) t { heard(self, _cmd); return @[ @"one", @"two" ]; }
- (NSToolbarItem *) toolbar: (NSToolbar *) t itemForItemIdentifier: (NSString *) i willBeInsertedIntoToolbar: (BOOL) y { heard(self, _cmd); NSToolbarItem *x = [[[NSToolbarItem alloc] initWithItemIdentifier: i] autorelease]; [x setLabel: i]; [x setTarget: self]; [x setAction: @selector(act:)]; return x; }
TOLD(toolbarWillAddItem) TOLD(toolbarDidRemoveItem) YES_TO(validateToolbarItem) YES_TO(validateMenuItem) YES_TO(validateUserInterfaceItem) TOLD(act)
// a table, an outline
- (NSInteger) numberOfRowsInTableView: (NSTableView *) t { heard(self, _cmd); return 3; }
- (id) tableView: (NSTableView *) t objectValueForTableColumn: (NSTableColumn *) c row: (NSInteger) r { heard(self, _cmd); return @"cell"; }
- (void) tableView: (NSTableView *) t willDisplayCell: (id) x forTableColumn: (NSTableColumn *) c row: (NSInteger) r { heard(self, _cmd); }
- (BOOL) tableView: (NSTableView *) t shouldSelectRow: (NSInteger) r { heard(self, _cmd); return YES; }
- (BOOL) selectionShouldChangeInTableView: (NSTableView *) t { heard(self, _cmd); return YES; }
TOLD(tableViewSelectionDidChange) TOLD(tableViewSelectionIsChanging)
- (NSInteger) outlineView: (NSOutlineView *) o numberOfChildrenOfItem: (id) i { heard(self, _cmd); return i ? 0 : 2; }
- (id) outlineView: (NSOutlineView *) o child: (NSInteger) n ofItem: (id) i { heard(self, _cmd); return n ? @"b" : @"a"; }
- (BOOL) outlineView: (NSOutlineView *) o isItemExpandable: (id) i { heard(self, _cmd); return NO; }
- (id) outlineView: (NSOutlineView *) o objectValueForTableColumn: (NSTableColumn *) c byItem: (id) i { heard(self, _cmd); return i; }
- (BOOL) outlineView: (NSOutlineView *) o shouldSelectItem: (id) i { heard(self, _cmd); return YES; }
TOLD(outlineViewSelectionDidChange)
// texts, tabs, menus, splits
TOLD(textDidChange) TOLD(textDidBeginEditing) TOLD(textDidEndEditing) TOLD(textViewDidChangeSelection) TOLD(controlTextDidChange) TOLD(controlTextDidBeginEditing) TOLD(controlTextDidEndEditing)
- (BOOL) textView: (NSTextView *) t shouldChangeTextInRange: (NSRange) r replacementString: (NSString *) s { heard(self, _cmd); return YES; }
- (BOOL) textView: (NSTextView *) t doCommandBySelector: (SEL) s { heard(self, _cmd); return NO; }
- (void) tabView: (NSTabView *) t didSelectTabViewItem: (id) i { heard(self, _cmd); }
- (void) tabView: (NSTabView *) t willSelectTabViewItem: (id) i { heard(self, _cmd); }
- (BOOL) tabView: (NSTabView *) t shouldSelectTabViewItem: (id) i { heard(self, _cmd); return YES; }
TOLD(tabViewDidChangeNumberOfTabViewItems) TOLD(menuNeedsUpdate) TOLD(menuWillOpen) TOLD(menuDidClose) TOLD(splitViewDidResizeSubviews) TOLD(splitViewWillResizeSubviews)
// the application
TOLD(applicationWillFinishLaunching) TOLD(applicationDidFinishLaunching) TOLD(applicationDidBecomeActive) TOLD(applicationWillBecomeActive) TOLD(applicationDidResignActive) TOLD(applicationWillResignActive) TOLD(applicationDidUpdate) TOLD(applicationWillUpdate)
TOLD(applicationDidHide) TOLD(applicationWillHide) TOLD(applicationDidUnhide) TOLD(applicationWillUnhide) TOLD(applicationDidChangeOcclusionState) TOLD(applicationDidChangeScreenParameters) TOLD(applicationWillTerminate)
- (BOOL) applicationShouldOpenUntitledFile: (id) a { heard(self, _cmd); return NO; }
- (BOOL) applicationShouldHandleReopen: (id) a hasVisibleWindows: (BOOL) y { heard(self, _cmd); return YES; }
- (BOOL) applicationSupportsSecureRestorableState: (id) a { heard(self, _cmd); return YES; }
- (BOOL) applicationShouldTerminateAfterLastWindowClosed: (id) a { heard(self, _cmd); return NO; }
- (NSMenu *) applicationDockMenu: (id) a { heard(self, _cmd); return nil; }
- (void) observeValueForKeyPath: (NSString *) k ofObject: (id) o change: (NSDictionary *) c context: (void *) x { heard(self, _cmd); }
@end

#define DO(who, cls, name, code) do { id _w = (id)(who); printf("CALL\t%s\t%s\n", cls, name); [said removeAllObjects]; called = _w; listening = YES; @try { code; } @catch (id e) { listening = NO; printf("\traised\t%s\n", [[e description] UTF8String]); } listening = NO; fflush(stdout); } while (0)
static void turn(double s) { [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: s]]; }
static OurHelper *helper;
static id view(Class c, NSRect r) { return [[[ours(c) alloc] initWithFrame: r] autorelease]; }
static NSToolbar *toolbar(NSString *name) { NSToolbar *t = [[[NSToolbar alloc] initWithIdentifier: name] autorelease]; [t setDelegate: (id) helper]; return t; }
static id table(Class c, NSView *in) { id t = view(c, NSMakeRect(0, 0, 200, 100)); NSTableColumn *k = [[[NSTableColumn alloc] initWithIdentifier: @"k"] autorelease]; [t addTableColumn: k]; if (c == [NSOutlineView class]) [t setOutlineTableColumn: k]; NSScrollView *s = [[[NSScrollView alloc] initWithFrame: NSMakeRect(0, 0, 200, 100)] autorelease]; [s setDocumentView: t]; [in addSubview: s]; return t; }

static void windows(Class base) {
    const char *k = class_getName(base); Class c = ours(base); id w = nil, w2;
    const NSUInteger style = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable;
    w = [c alloc]; DO(w, k, "initWithContentRect:styleMask:backing:defer:", w = [w initWithContentRect: NSMakeRect(100, 100, 400, 300) styleMask: style backing: NSBackingStoreBuffered defer: NO]);
    [w setReleasedWhenClosed: NO]; [w setDelegate: (id) helper];
    w2 = [[c alloc] initWithContentRect: NSMakeRect(600, 100, 300, 300) styleMask: style backing: NSBackingStoreBuffered defer: NO]; [w2 setReleasedWhenClosed: NO]; [w2 setDelegate: (id) helper];
    NSView *content = view([NSView class], NSMakeRect(0, 0, 400, 300)), *a = view([NSView class], NSMakeRect(10, 10, 100, 100)), *b = view([NSTextField class], NSMakeRect(10, 150, 100, 22)); [content addSubview: a]; [content addSubview: b];
    [w setContentView: view([NSView class], NSMakeRect(0, 0, 400, 300))]; DO(w, k, "setContentView:", [w setContentView: content]); DO(w, k, "setToolbar:", [w setToolbar: toolbar([NSString stringWithFormat: @"%s", k])]);
    DO(w, k, "center", [w center]); DO(w, k, "setTitle:", [w setTitle: @"a title"]); DO(w, k, "setFrame:display:", [w setFrame: NSMakeRect(120, 130, 500, 400) display: YES]);
    DO(w, k, "makeKeyAndOrderFront:", [w makeKeyAndOrderFront: nil]); turn(0.1); [w2 makeKeyAndOrderFront: nil]; turn(0.05);
    DO(w, k, "makeKeyAndOrderFront:", [w makeKeyAndOrderFront: nil]); DO(w, k, "makeFirstResponder:", [w makeFirstResponder: b]); DO(w, k, "makeFirstResponder:", [w makeFirstResponder: a]);
    DO(w, k, "setFrame:display:", [w setFrame: NSMakeRect(100, 100, 450, 350) display: YES]); DO(w, k, "setFrame:display:animate:", [w setFrame: NSMakeRect(110, 100, 460, 350) display: YES animate: YES]);
    DO(w, k, "setFrameOrigin:", [w setFrameOrigin: NSMakePoint(130, 140)]); DO(w, k, "setFrameTopLeftPoint:", [w setFrameTopLeftPoint: NSMakePoint(140, 700)]); DO(w, k, "setContentSize:", [w setContentSize: NSMakeSize(420, 330)]);
    DO(w, k, "isZoomed", [w isZoomed]); DO(w, k, "zoom:", [w zoom: nil]); DO(w, k, "zoom:", [w zoom: nil]); DO(w, k, "resetCursorRects", [w resetCursorRects]);
    DO(w, k, "displayIfNeeded", { [content setNeedsDisplay: YES]; [w displayIfNeeded]; }); DO(w, k, "layoutIfNeeded", { [content setNeedsLayout: YES]; [w layoutIfNeeded]; });
    DO(w, k, "encodeRestorableStateWithCoder:", { NSKeyedArchiver *r = [[NSKeyedArchiver alloc] initRequiringSecureCoding: NO]; [r setDelegate: (id) helper]; [w encodeRestorableStateWithCoder: r]; [r finishEncoding]; });
    DO(w, k, "makeKeyWindow", { [w2 makeKeyWindow]; [w makeKeyWindow]; }); DO(w, k, "makeMainWindow", [w makeMainWindow]); DO(w, k, "orderFront:", [w orderFront: nil]); DO(w, k, "orderFrontRegardless", [w orderFrontRegardless]);
    DO(w, k, "setStyleMask:", [w setStyleMask: style & ~NSWindowStyleMaskResizable]); DO(w, k, "setStyleMask:", [w setStyleMask: style | NSWindowStyleMaskFullSizeContentView]); DO(w, k, "setAppearance:", [w setAppearance: [NSAppearance appearanceNamed: NSAppearanceNameDarkAqua]]); DO(w, k, "setLevel:", [w setLevel: NSFloatingWindowLevel]);
    DO(w, k, "miniaturize:", [w miniaturize: nil]); turn(0.05); DO(w, k, "deminiaturize:", [w deminiaturize: nil]); turn(0.05);
    [w2 orderFront: nil]; [w makeKeyAndOrderFront: nil]; turn(0.05); if (![w isKeyWindow]) printf("NOTE\t%s isn't the key window\n", k); DO(w, k, "orderOut:", { [w orderOut: nil]; }); DO(w, k, "orderWindow:relativeTo:", [w orderWindow: NSWindowAbove relativeTo: 0]); [w makeKeyAndOrderFront: nil];
    DO(w, k, "beginSheet:completionHandler:", [w beginSheet: w2 completionHandler: ^(NSModalResponse r) { }]); turn(0.05); DO(w, k, "endSheet:", [w endSheet: w2]); turn(0.05);
    DO(w, k, "addChildWindow:ordered:", [w addChildWindow: w2 ordered: NSWindowAbove]); DO(w, k, "removeChildWindow:", [w removeChildWindow: w2]);
    [w2 orderFront: nil]; DO(w, k, "performClose:", [w performClose: nil]); [w2 orderFront: nil]; [w makeKeyAndOrderFront: nil]; turn(0.05); DO(w, k, "close", { [w close]; }); [w2 close];
}

static void views(void) {
    NSWindow *w = [[ours([NSWindow class]) alloc] initWithContentRect: NSMakeRect(100, 100, 400, 300) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO]; NSView *content = [w contentView]; [w makeKeyAndOrderFront: nil];
    NSView *a = view([NSView class], NSMakeRect(0, 0, 100, 100)), *b = view([NSView class], NSMakeRect(5, 5, 50, 50)), *c = view([NSView class], NSMakeRect(5, 5, 50, 50));
    { NSView *n = [ours([NSView class]) alloc]; DO(n, "NSView", "initWithFrame:", [n initWithFrame: NSMakeRect(0, 0, 100, 100)]); }
    DO(content, "NSView", "addSubview:", [content addSubview: a]); DO(a, "NSView", "addSubview:", [a addSubview: b]); DO(a, "NSView", "addSubview:positioned:relativeTo:", [a addSubview: c positioned: NSWindowBelow relativeTo: b]);
    DO(a, "NSView", "setFrame:", [a setFrame: NSMakeRect(10, 10, 120, 130)]); DO(a, "NSView", "setFrameSize:", [a setFrameSize: NSMakeSize(140, 150)]); DO(a, "NSView", "setFrameOrigin:", [a setFrameOrigin: NSMakePoint(3, 4)]); DO(a, "NSView", "setHidden:", [a setHidden: YES]); DO(a, "NSView", "setHidden:", [a setHidden: NO]);
    DO(a, "NSView", "hitTest:", [a hitTest: NSMakePoint(20, 20)]); DO(a, "NSView", "setNeedsDisplay:", [a setNeedsDisplay: YES]); DO(a, "NSView", "display", [a display]); DO(a, "NSView", "layoutSubtreeIfNeeded", { [a setNeedsLayout: YES]; [a layoutSubtreeIfNeeded]; });
    DO(a, "NSView", "setWantsLayer:", [a setWantsLayer: YES]); DO(b, "NSView", "setLayer:", [b setLayer: [CALayer layer]]); DO(a, "NSView", "sortSubviewsUsingFunction:context:", 0);
    DO(a, "NSView", "removeAllToolTips", { [a setToolTip: @"tip"]; [a removeAllToolTips]; }); DO(a, "NSView", "updateTrackingAreas", [a updateTrackingAreas]);
    DO(a, "NSView", "interpretKeyEvents:", [a interpretKeyEvents: @[ [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: 0 timestamp: 1 windowNumber: [w windowNumber] context: nil characters: @"\r" charactersIgnoringModifiers: @"\r" isARepeat: NO keyCode: 36] ]]);
    DO(a, "NSView", "replaceSubview:with:", [a replaceSubview: b with: view([NSView class], NSMakeRect(0, 0, 9, 9))]); DO(a, "NSView", "removeFromSuperview", [a removeFromSuperview]); [content addSubview: a]; DO(a, "NSView", "removeFromSuperviewWithoutNeedingDisplay", [a removeFromSuperviewWithoutNeedingDisplay]);
    NSTableView *t = table([NSTableView class], content); DO(t, "NSTableView", "setDataSource:", [t setDataSource: (id) helper]); DO(t, "NSTableView", "setDelegate:", [t setDelegate: (id) helper]); DO(t, "NSTableView", "reloadData", [t reloadData]); turn(0.05);
    DO(t, "NSTableView", "selectRowIndexes:byExtendingSelection:", [t selectRowIndexes: [NSIndexSet indexSetWithIndex: 1] byExtendingSelection: NO]); DO(t, "NSTableView", "display", [t display]); DO(t, "NSTableView", "deselectAll:", [t deselectAll: nil]);
    NSOutlineView *o = table([NSOutlineView class], content); DO(o, "NSOutlineView", "setDataSource:", [o setDataSource: (id) helper]); DO(o, "NSOutlineView", "setDelegate:", [o setDelegate: (id) helper]); DO(o, "NSOutlineView", "reloadData", [o reloadData]);
    NSTextView *x = view([NSTextView class], NSMakeRect(0, 0, 100, 100)); [content addSubview: x]; [x setDelegate: (id) helper]; [w makeFirstResponder: x];
    { NSTextView *n = [ours([NSTextView class]) alloc]; DO(n, "NSTextView", "initWithFrame:", [n initWithFrame: NSMakeRect(0, 0, 100, 100)]); } DO(x, "NSTextView", "setString:", [x setString: @"some text"]); DO(x, "NSTextView", "insertText:replacementRange:", [x insertText: @"more" replacementRange: NSMakeRange(NSNotFound, 0)]); DO(x, "NSTextView", "setSelectedRange:", [x setSelectedRange: NSMakeRange(1, 2)]);
    NSTextField *f = view([NSTextField class], NSMakeRect(0, 0, 100, 22)); [content addSubview: f]; [f setDelegate: (id) helper]; DO(f, "NSTextField", "selectText:", [f selectText: nil]); DO(f, "NSTextField", "becomeFirstResponder", [f becomeFirstResponder]);
    NSToolbar *bar = toolbar(@"views"); [w setToolbar: bar]; DO(bar, "NSToolbar", "insertItemWithItemIdentifier:atIndex:", [bar insertItemWithItemIdentifier: @"three" atIndex: 0]); DO(bar, "NSToolbar", "removeItemAtIndex:", [bar removeItemAtIndex: 0]); DO(bar, "NSToolbar", "validateVisibleItems", [bar validateVisibleItems]);
    NSTabView *tabs = view([NSTabView class], NSMakeRect(0, 0, 200, 200)); [tabs setDelegate: (id) helper]; for (int i = 0; i < 2; i++) { NSTabViewItem *ti = [[[NSTabViewItem alloc] initWithIdentifier: @(i)] autorelease]; [ti setView: view([NSView class], NSMakeRect(0, 0, 100, 100))]; DO(tabs, "NSTabView", "addTabViewItem:", [tabs addTabViewItem: ti]); } [content addSubview: tabs]; DO(tabs, "NSTabView", "selectTabViewItemAtIndex:", [tabs selectTabViewItemAtIndex: 1]);
    NSSplitView *split = view([NSSplitView class], NSMakeRect(0, 0, 200, 200)); [split setDelegate: (id) helper]; [split addSubview: view([NSView class], NSMakeRect(0, 0, 100, 90))]; [split addSubview: view([NSView class], NSMakeRect(0, 100, 100, 90))]; DO(split, "NSSplitView", "adjustSubviews", [split adjustSubviews]); DO(split, "NSSplitView", "setPosition:ofDividerAtIndex:", [split setPosition: 50 ofDividerAtIndex: 0]);
    NSMenu *m = [[NSMenu alloc] initWithTitle: @"m"]; [m addItemWithTitle: @"x" action: @selector(act:) keyEquivalent: @"y"]; [[m itemAtIndex: 0] setTarget: helper]; [m setDelegate: (id) helper]; NSMenu *root = [[NSMenu alloc] initWithTitle: @"bar"]; [[root addItemWithTitle: @"m" action: NULL keyEquivalent: @""] setSubmenu: m]; DO(m, "NSMenu", "update", [m update]); DO(m, "NSMenu", "performKeyEquivalent:", [root performKeyEquivalent: [NSEvent keyEventWithType: NSEventTypeKeyDown location: NSZeroPoint modifierFlags: NSEventModifierFlagCommand timestamp: 1 windowNumber: 0 context: nil characters: @"y" charactersIgnoringModifiers: @"y" isARepeat: NO keyCode: 16]]);
}

static void controllers(void) {
    Class vc = ours([NSViewController class]), wc = ours([NSWindowController class]); NSViewController *v = [vc alloc]; DO(v, "NSViewController", "init", v = [v init]); [v setView: view([NSView class], NSMakeRect(0, 0, 200, 100))];
    NSWindow *w = [[ours([NSWindow class]) alloc] initWithContentRect: NSMakeRect(100, 100, 400, 300) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskClosable backing: NSBackingStoreBuffered defer: NO]; [w setReleasedWhenClosed: NO]; [w setDelegate: (id) helper];
    DO(w, "NSWindow", "setContentViewController:", [w setContentViewController: v]); [v release]; v = [[vc alloc] init]; DO(w, "NSWindow", "setContentViewController:", [w setContentViewController: v]); [v setView: view([NSView class], NSMakeRect(0, 0, 200, 100))]; NSWindowController *c = [wc alloc]; DO(c, "NSWindowController", "initWithWindow:", c = [c initWithWindow: w]); { NSWindowController *n = [wc alloc]; DO(n, "NSWindowController", "init", [n init]); }
    NSWindow *beside = [[ours([NSWindow class]) alloc] initWithContentRect: NSMakeRect(500, 100, 400, 300) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO]; [beside setReleasedWhenClosed: NO]; [beside setDelegate: (id) helper]; [beside makeKeyAndOrderFront: nil]; turn(0.05); DO(c, "NSWindowController", "showWindow:", [c showWindow: nil]); turn(0.05); DO(c, "NSWindowController", "close", [c close]); NSViewController *child = [[vc alloc] init]; [child setView: view([NSView class], NSMakeRect(0, 0, 20, 10))]; DO(v, "NSViewController", "addChildViewController:", [v addChildViewController: child]); DO(child, "NSViewController", "removeFromParentViewController", [child removeFromParentViewController]);
}

int main(int argc, char **argv) { @autoreleasepool {
    char line[300]; FILE *f = argc > 1 ? fopen(argv[1], "r") : NULL; names = calloc(4000, sizeof *names);
    while (f && name_count < 4000 && fgets(line, sizeof line, f)) { line[strcspn(line, "\n")] = 0; names[name_count++] = strdup(line); }
    said = [NSMutableSet new]; helper = [OurHelper new]; NSApplication *app = [NSApplication sharedApplication]; [app setActivationPolicy: NSApplicationActivationPolicyRegular]; [app setDelegate: (id) helper];
    DO(app, "NSApplication", "finishLaunching", [app finishLaunching]); DO(app, "NSApplication", "activateIgnoringOtherApps:", [app activateIgnoringOtherApps: YES]); turn(0.1);
    windows([NSWindow class]); windows([NSPanel class]); views(); controllers();
    DO(app, "NSApplication", "updateWindows", [app updateWindows]); [app addObserver: helper forKeyPath: @"effectiveAppearance" options: 0 context: NULL]; DO(app, "NSApplication", "setAppearance:", [app setAppearance: [NSAppearance appearanceNamed: NSAppearanceNameDarkAqua]]);
    int n = objc_getClassList(NULL, 0); Class *all = calloc(n, sizeof *all); objc_getClassList(all, n);
    for (int i = 0; i < n; i++) if (!strncmp(class_getName(all[i]), "Our", 3)) { unsigned k = 0; Method *m = class_copyMethodList(all[i], &k); for (unsigned j = 0; j < k; j++) printf("WATCH\t%s\t%s\n", class_getName(all[i]), sel_getName(method_getName(m[j]))); }
    printf("END\n"); fflush(stdout); _Exit(0);
} }

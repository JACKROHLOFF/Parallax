// Asked by the cloud lab, 24 December 2026: which callbacks does a window or view call make while it runs, and which come later from the run loop?
// Why it matters: an app that holds a lock while it shows its window waits for itself forever when its -drawRect: is called inside that call. Tao, the window
// library of every Tauri app, does: four apps of the farm (textus, tine, orcasheets, spectra-app) open their window on macOS 27.3.1 and hang in Darling.
// Each line: the kind of view, what was called, the callbacks during the call, and those until the next step (0.4 s of the running event loop).
// Kinds: plain (as the view comes), layer (wantsLayer = YES, draws), update (wantsLayer and wantsUpdateLayer). x3 = three times in a row.
// Build: clang -framework AppKit callback-timing.m -o callback-timing (no ARC); run it with a screen; it ends by itself after about half a minute.
#import <AppKit/AppKit.h>
#include <stdio.h>

static NSMutableArray *heard;
static void hear(NSString *what) {
    if ([NSThread isMainThread]) [heard addObject: what];
    else [heard performSelectorOnMainThread: @selector(addObject:) withObject: [what stringByAppendingString: @" (another thread)"] waitUntilDone: NO];
}

@interface Probe : NSView { @public NSString *name; BOOL updates; } @end
@implementation Probe
- (NSString *) say: (const char *) what { return [NSString stringWithFormat: @"%@%s", name, what]; }
- (BOOL) isFlipped { return YES; }
- (BOOL) wantsUpdateLayer { return updates; }
- (void) updateLayer { hear([self say: "updateLayer"]); }
- (void) drawRect: (NSRect) r { hear([self say: "drawRect"]); }
- (void) viewWillDraw { hear([self say: "viewWillDraw"]); [super viewWillDraw]; }
- (void) layout { hear([self say: "layout"]); [super layout]; }
- (void) updateConstraints { hear([self say: "updateConstraints"]); [super updateConstraints]; }
- (void) viewWillMoveToWindow: (NSWindow *) w { hear([self say: w ? "willMoveToWindow" : "willMoveToNoWindow"]); [super viewWillMoveToWindow: w]; }
- (void) viewDidMoveToWindow { hear([self say: "didMoveToWindow"]); [super viewDidMoveToWindow]; }
- (void) setFrameSize: (NSSize) s { hear([self say: "setFrameSize"]); [super setFrameSize: s]; }
- (void) viewDidHide { hear([self say: "didHide"]); [super viewDidHide]; }
- (void) viewDidUnhide { hear([self say: "didUnhide"]); [super viewDidUnhide]; }
- (void) viewDidChangeBackingProperties { hear([self say: "didChangeBacking"]); [super viewDidChangeBackingProperties]; }
- (void) viewDidChangeEffectiveAppearance { hear([self say: "didChangeAppearance"]); [super viewDidChangeEffectiveAppearance]; }
- (void) updateTrackingAreas { hear([self say: "updateTrackingAreas"]); [super updateTrackingAreas]; }
- (BOOL) acceptsFirstResponder { return YES; }
- (BOOL) becomeFirstResponder { hear([self say: "becomeFirstResponder"]); return YES; }
- (BOOL) resignFirstResponder { hear([self say: "resignFirstResponder"]); return YES; }
@end

@interface Steps : NSObject <NSApplicationDelegate, NSWindowDelegate> { @public NSMutableArray *names, *blocks; NSUInteger at; NSString *kind; Probe *root, *child; NSWindow *window; } @end
@implementation Steps
#define TOLD(method, word) - (void) method: (NSNotification *) n { hear(@"window " word); }
TOLD(windowDidBecomeKey, "didBecomeKey") TOLD(windowDidResignKey, "didResignKey") TOLD(windowDidBecomeMain, "didBecomeMain") TOLD(windowDidResignMain, "didResignMain")
TOLD(windowDidResize, "didResize") TOLD(windowDidMove, "didMove") TOLD(windowWillMove, "willMove") TOLD(windowDidExpose, "didExpose") TOLD(windowWillClose, "willClose")
TOLD(windowDidChangeOcclusionState, "didChangeOcclusion") TOLD(windowDidChangeScreen, "didChangeScreen") TOLD(windowDidChangeBackingProperties, "didChangeBacking")
TOLD(windowDidMiniaturize, "didMiniaturize") TOLD(windowDidDeminiaturize, "didDeminiaturize")
- (NSSize) windowWillResize: (NSWindow *) w toSize: (NSSize) s { hear(@"window willResize"); return s; }
- (void) add: (NSString *) name : (void (^)(void)) block { [names addObject: name]; [blocks addObject: [[block copy] autorelease]]; }

static NSString *joined(void) {
    NSMutableArray *out = [NSMutableArray array];
    NSUInteger n = [heard count];
    for (NSUInteger i = 0; i < n;) {
        NSUInteger same = 1;
        while (i + same < n && [heard[i] isEqual: heard[i + same]]) same++;
        [out addObject: same > 1 ? [NSString stringWithFormat: @"%@ x%lu", heard[i], (unsigned long) same] : heard[i]];
        i += same;
    }
    [heard removeAllObjects];
    return [out count] ? [out componentsJoinedByString: @", "] : @"nothing";
}

- (void) step: (NSTimer *) t {
    if (at > 0) printf("    later: %s\n", [joined() UTF8String]);
    [heard removeAllObjects];
    if (at == [names count]) { fflush(stdout); exit(0); }
    printf("%s\n", [names[at] UTF8String]); fflush(stdout);
    ((void (^)(void)) blocks[at])();
    printf("    during: %s\n", [joined() UTF8String]); fflush(stdout);
    at++;
}

- (void) kind: (NSString *) k {
    BOOL layer = ![k isEqual: @"plain"], updates = [k isEqual: @"update"];
#define DO(what, ...) [self add: [NSString stringWithFormat: @"%@: %s", k, what] : ^{ __VA_ARGS__; }]
    DO("a new window with a content view and a view in it, not shown",
       window = [[NSWindow alloc] initWithContentRect: NSMakeRect(200, 200, 300, 200) styleMask: NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable
                                              backing: NSBackingStoreBuffered defer: NO];
       window.releasedWhenClosed = NO; window.animationBehavior = NSWindowAnimationBehaviorNone; window.delegate = self;
       root = [[Probe alloc] initWithFrame: NSMakeRect(0, 0, 300, 200)]; root->name = @"root "; root->updates = updates; root.wantsLayer = layer;
       child = [[Probe alloc] initWithFrame: NSMakeRect(10, 10, 100, 50)]; child->name = @"child "; child->updates = updates;
       [root addSubview: child]; window.contentView = root);
    DO("makeKeyAndOrderFront: for the first time", [window makeKeyAndOrderFront: nil]);
    DO("setNeedsDisplay: YES of the child", child.needsDisplay = YES);
    DO("setNeedsDisplay: YES, then displayIfNeeded of the child", child.needsDisplay = YES; [child displayIfNeeded]);
    DO("setNeedsDisplay: YES, then displayIfNeeded of the window", child.needsDisplay = YES; [window displayIfNeeded]);
    DO("display of the child", [child display]);
    DO("display of the window", [window display]);
    DO("setNeedsLayout: YES of the child", child.needsLayout = YES);
    DO("setNeedsLayout: YES, then layoutSubtreeIfNeeded of the root", child.needsLayout = YES; [root layoutSubtreeIfNeeded]);
    DO("setNeedsLayout: YES, then layoutIfNeeded of the window", child.needsLayout = YES; [window layoutIfNeeded]);
    DO("setFrame:display: YES of the window, larger", NSRect f = window.frame; f.size.width += 40; [window setFrame: f display: YES]);
    DO("setFrame:display: NO of the window, larger", NSRect f = window.frame; f.size.width += 40; [window setFrame: f display: NO]);
    DO("setFrame:display: YES of the window, moved", NSRect f = window.frame; f.origin.x += 40; [window setFrame: f display: YES]);
    DO("setFrameOrigin: of the window", [window setFrameOrigin: NSMakePoint(260, 260)]);
    DO("setContentSize: of the window", [window setContentSize: NSMakeSize(320, 240)]);
    DO("setFrameSize: of the child", [child setFrameSize: NSMakeSize(120, 60)]);
    DO("setHidden: YES of the child", child.hidden = YES);
    DO("setHidden: NO of the child", child.hidden = NO);
    DO("makeFirstResponder: the child", [window makeFirstResponder: child]);
    DO("setTitle: of the window", window.title = @"Another title");
    DO("setAppearance: dark of the window", window.appearance = [NSAppearance appearanceNamed: NSAppearanceNameDarkAqua]);
    DO("orderOut: of the window", [window orderOut: nil]);
    DO("setNeedsDisplay: YES of the child while the window is out", child.needsDisplay = YES);
    DO("orderFront: again", [window orderFront: nil]);
    DO("orderFront: of a window that is there", [window orderFront: nil]);
    DO("makeKeyWindow", [window makeKeyWindow]);
    DO("removeFromSuperview of the child", [[child retain] removeFromSuperview]);
    DO("addSubview: of the child", [root addSubview: child]);
    DO("close of the window", [window close]);
    DO("orderFrontRegardless of a new window", NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(300, 300, 200, 100) styleMask: NSWindowStyleMaskBorderless backing: NSBackingStoreBuffered defer: YES];
       Probe *v = [[Probe alloc] initWithFrame: NSMakeRect(0, 0, 200, 100)]; v->name = @"other "; v->updates = updates; v.wantsLayer = layer; w.contentView = v; w.delegate = self; w.releasedWhenClosed = NO;
       [heard removeAllObjects]; [w orderFrontRegardless]; window = w);
    DO("close of that window", [window close]);
}

- (void) applicationDidFinishLaunching: (NSNotification *) n {
    names = [NSMutableArray new]; blocks = [NSMutableArray new];
    for (NSString *k in @[@"plain", @"layer", @"update"]) [self kind: k];
    [NSApp activateIgnoringOtherApps: YES];
    [NSTimer scheduledTimerWithTimeInterval: 0.4 target: self selector: @selector(step:) userInfo: nil repeats: YES];
}
@end

int main(void) {
    @autoreleasepool {
        heard = [NSMutableArray new];
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular];
        [NSApp setDelegate: [Steps new]];
        [NSApp run];
    }
    return 0;
}

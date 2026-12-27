// When does AppKit put "Quit and Keep Windows" behind "Quit App"? One line a case; run as an app in front: quit-and-keep-windows CASE. clang -framework Cocoa
#import <Cocoa/Cocoa.h>
static NSString *kase;
static void tell(const char *when) { NSMenu *m = [NSApp.mainMenu itemAtIndex:0].submenu; [m update]; printf("%s %s:", kase.UTF8String, when); for (NSMenuItem *i in m.itemArray) printf(" '%s' %s key '%s' %lx alt %d on %d;", i.title.UTF8String, i.action ? sel_getName(i.action) : "-", i.keyEquivalent.UTF8String, (unsigned long)i.keyEquivalentModifierMask, i.alternate, i.enabled); printf("\n"); }
@interface D : NSObject <NSApplicationDelegate> @end
@implementation D
- (void)applicationWillFinishLaunching:(NSNotification *)n { tell("will finish"); }
- (void)applicationDidFinishLaunching:(NSNotification *)n {
    tell("did finish");
    if (![kase containsString:@"nowindow"]) { NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:NO]; w.title = @"W"; if ([kase containsString:@"norestore"]) w.restorable = NO; if ([kase containsString:@"yesrestore"]) w.restorable = YES; if ([kase containsString:@"offon"]) { w.restorable = NO; w.restorable = YES; }
        if ([kase containsString:@"class"]) w.restorationClass = [D class]; if ([kase containsString:@"invalid"]) [w invalidateRestorableState]; if ([kase containsString:@"disable"]) [w disableSnapshotRestoration]; if ([kase containsString:@"saved"]) w.frameAutosaveName = @"Q";
        if ([kase containsString:@"late"]) { [w makeKeyAndOrderFront:nil]; dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC / 2), dispatch_get_main_queue(), ^{ w.restorable = NO; tell("at once after"); }); }
        if ([kase containsString:@"second"]) { NSWindow *v = [[NSWindow alloc] initWithContentRect:NSMakeRect(400, 100, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:NO]; v.restorable = NO; [v orderFront:nil]; }
        if ([kase containsString:@"unseen"]) { NSWindow *v = [[NSWindow alloc] initWithContentRect:NSMakeRect(400, 100, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:NO]; v.restorable = NO; }
        if ([kase containsString:@"close"]) [w performSelector:@selector(close) withObject:nil afterDelay:0.5]; [w makeKeyAndOrderFront:nil]; }
    for (int s = 1; s <= 8; s++) dispatch_after(dispatch_time(DISPATCH_TIME_NOW, s * NSEC_PER_SEC), dispatch_get_main_queue(), ^{ char w[40]; snprintf(w, sizeof w, "after %d s", s); tell(w); if (s == 8) { fflush(stdout); [NSApp terminate:nil]; } });
}
- (BOOL)respondsToSelector:(SEL)s { if (s == @selector(applicationSupportsSecureRestorableState:) && [kase containsString:@"silent"]) return NO; return [super respondsToSelector:s]; }
- (BOOL)applicationSupportsSecureRestorableState:(NSApplication *)a { return ![kase containsString:@"insecure"]; }
@end
int main(int argc, char **argv) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); kase = @(argc > 1 ? argv[1] : "plain");
    if ([kase containsString:@"keeps"]) [NSUserDefaults.standardUserDefaults registerDefaults:@{@"NSQuitAlwaysKeepsWindows": @YES}];
    if ([kase containsString:@"loses"]) [NSUserDefaults.standardUserDefaults registerDefaults:@{@"NSQuitAlwaysKeepsWindows": @NO}];
    [NSApplication sharedApplication]; [NSApp setActivationPolicy:[kase containsString:@"accessory"] ? NSApplicationActivationPolicyAccessory : NSApplicationActivationPolicyRegular]; NSApp.delegate = [D new];
    NSMenu *bar = [NSMenu new], *m = [[NSMenu alloc] initWithTitle:@"App"]; [bar addItemWithTitle:@"App" action:NULL keyEquivalent:@""].submenu = m;
    [m addItemWithTitle:@"About" action:@selector(orderFrontStandardAboutPanel:) keyEquivalent:@""];
    NSMenuItem *q = [m addItemWithTitle:[kase containsString:@"other"] ? @"Leave now" : @"Quit App" action:@selector(terminate:) keyEquivalent:[kase containsString:@"nokey"] ? @"" : @"q"];
    if ([kase containsString:@"target"]) q.target = NSApp;
    if ([kase containsString:@"last"]) [m addItemWithTitle:@"Behind" action:@selector(hide:) keyEquivalent:@""];
    NSApp.mainMenu = bar; [NSApp run];
} return 0; }

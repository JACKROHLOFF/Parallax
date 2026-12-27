// explore-me: a small app whose functions are known, to test the explorer (explore.h) on macOS and in Darling. ./explore-me lays itself into a bundle and starts that with the witness (WITNESS_LIB) in it, asks it to explore, and prints what it says.
#import <AppKit/AppKit.h>
#include <signal.h>

@interface Me : NSObject <NSApplicationDelegate, NSTableViewDataSource> { NSWindow *_window; NSTextField *_says; NSTabView *_tabs; }
@end
@implementation Me
- (void)says:(NSString *)what { _says.stringValue = what; }
- (void)pushed:(id)sender { [self says:[NSString stringWithFormat:@"pushed %@", [sender title]]]; }
- (void)ticked:(NSButton *)sender { [[NSUserDefaults standardUserDefaults] setInteger:sender.state forKey:sender.title]; }
- (void)chosen:(NSPopUpButton *)sender { [self says:[NSString stringWithFormat:@"chosen %@", sender.titleOfSelectedItem]]; }
- (void)part:(NSSegmentedControl *)sender { [self says:[NSString stringWithFormat:@"part %ld", (long)sender.selectedSegment]]; }
- (void)slid:(NSSlider *)sender { [self says:sender.doubleValue > 50 ? @"slid up" : @"slid down"]; }
- (void)asks:(id)sender { NSAlert *a = [NSAlert new]; a.messageText = @"Really?"; [a addButtonWithTitle:@"Yes"]; [a addButtonWithTitle:@"No"]; NSModalResponse r = [a runModal]; [self says:r == NSAlertFirstButtonReturn ? @"yes" : r == NSAlertSecondButtonReturn ? @"no" : @"neither"]; }
- (void)sheet:(id)sender { NSAlert *a = [NSAlert new]; a.messageText = @"On the window?"; [a addButtonWithTitle:@"Fine"]; [a beginSheetModalForWindow:_window completionHandler:^(NSModalResponse r) { [self says:r == NSAlertFirstButtonReturn ? @"fine" : @"not fine"]; }]; }
- (void)web:(id)sender { [[NSWorkspace sharedWorkspace] openURL:[NSURL URLWithString:@"https://example.org/page"]]; }
- (void)throws:(id)sender { [NSException raise:@"MeException" format:@"on purpose"]; }
- (void)nothing:(id)sender { }
- (void)second:(id)sender { NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(300, 300, 200, 100) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable backing:NSBackingStoreBuffered defer:NO]; w.releasedWhenClosed = NO; w.title = @"Second";
    NSButton *b = [NSButton buttonWithTitle:@"In the second" target:self action:@selector(pushed:)]; b.frame = NSMakeRect(20, 30, 150, 32); [w.contentView addSubview:b]; [w makeKeyAndOrderFront:nil]; }
- (NSInteger)numberOfRowsInTableView:(NSTableView *)t { return 5; }
- (id)tableView:(NSTableView *)t objectValueForTableColumn:(NSTableColumn *)c row:(NSInteger)r { return [NSString stringWithFormat:@"row %ld", (long)r]; }
- (NSMenu *)menu:(NSString *)title items:(NSArray *)items { NSMenu *m = [[NSMenu alloc] initWithTitle:title]; for (NSArray *i in items) [m addItemWithTitle:i[0] action:NSSelectorFromString(i[1]) keyEquivalent:@""].target = [i[1] hasPrefix:@"terminate"] ? nil : self; return m; }
- (void)applicationDidFinishLaunching:(NSNotification *)n {
    NSMenu *bar = [NSMenu new]; for (NSMenu *m in @[ [self menu:@"Me" items:@[ @[ @"Quit Me", @"terminate:" ] ]], [self menu:@"Do" items:@[ @[ @"Second Window", @"second:" ], @[ @"Nothing", @"nothing:" ], @[ @"Throw", @"throws:" ], @[ @"Ask", @"asks:" ], @[ @"Web Page", @"web:" ] ]] ]) [bar addItemWithTitle:m.title action:NULL keyEquivalent:@""].submenu = m;
    NSApp.mainMenu = bar;
    _window = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 480, 420) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO]; _window.title = @"Me"; _window.releasedWhenClosed = NO;
    NSView *v = _window.contentView; _says = [NSTextField labelWithString:@"says"]; _says.frame = NSMakeRect(20, 380, 300, 20); [v addSubview:_says]; CGFloat y = 340;
    NSButton *b = [NSButton buttonWithTitle:@"Push" target:self action:@selector(pushed:)]; b.frame = NSMakeRect(20, y, 100, 32); [v addSubview:b];
    b = [NSButton buttonWithTitle:@"Sheet" target:self action:@selector(sheet:)]; b.frame = NSMakeRect(130, y, 100, 32); [v addSubview:b];
    b = [NSButton buttonWithTitle:@"Off" target:self action:@selector(pushed:)]; b.frame = NSMakeRect(240, y, 100, 32); b.enabled = NO; [v addSubview:b]; y -= 30;
    for (NSString *t in @[ @"First tick", @"Second tick", @"Third tick" ]) { b = [NSButton checkboxWithTitle:t target:self action:@selector(ticked:)]; b.frame = NSMakeRect(20, y, 150, 20); [v addSubview:b]; y -= 24; }
    NSPopUpButton *p = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(20, y - 8, 150, 26) pullsDown:NO]; [p addItemsWithTitles:@[ @"One", @"Two", @"Three" ]]; p.target = self; p.action = @selector(chosen:); [v addSubview:p]; y -= 40;
    NSSegmentedControl *s = [NSSegmentedControl segmentedControlWithLabels:@[ @"A", @"B", @"C" ] trackingMode:NSSegmentSwitchTrackingSelectOne target:self action:@selector(part:)]; s.frame = NSMakeRect(20, y, 150, 26); [v addSubview:s]; y -= 36;
    NSSlider *l = [NSSlider sliderWithValue:10 minValue:0 maxValue:100 target:self action:@selector(slid:)]; l.frame = NSMakeRect(20, y, 150, 26); [v addSubview:l]; y -= 36;
    NSTextField *f = [NSTextField textFieldWithString:@""]; f.placeholderString = @"A name"; f.frame = NSMakeRect(20, y, 150, 24); [v addSubview:f];
    NSScrollView *scroll = [[NSScrollView alloc] initWithFrame:NSMakeRect(200, 20, 120, 280)]; NSTableView *t = [[NSTableView alloc] initWithFrame:scroll.bounds]; NSTableColumn *c = [[NSTableColumn alloc] initWithIdentifier:@"c"]; [t addTableColumn:c]; t.dataSource = self; scroll.documentView = t; [v addSubview:scroll]; [t reloadData];
    _tabs = [[NSTabView alloc] initWithFrame:NSMakeRect(330, 20, 140, 280)]; for (NSString *n in @[ @"Tab 1", @"Tab 2" ]) { NSTabViewItem *i = [[NSTabViewItem alloc] initWithIdentifier:n]; i.label = n; NSButton *in = [NSButton buttonWithTitle:[@"In " stringByAppendingString:n] target:self action:@selector(pushed:)]; in.frame = NSMakeRect(5, 100, 110, 32); [i.view addSubview:in]; [_tabs addTabViewItem:i]; } [v addSubview:_tabs];
    [_window makeKeyAndOrderFront:nil]; [NSApp activateIgnoringOtherApps:YES];
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        if (strstr(argv[0], ".app/")) { NSApplication *a = [NSApplication sharedApplication]; a.activationPolicy = NSApplicationActivationPolicyRegular; Me *me = [Me new]; a.delegate = me; [a run]; return 0; }
        NSFileManager *f = NSFileManager.defaultManager; NSString *here = [NSTemporaryDirectory() stringByAppendingPathComponent:@"explore-me"], *app = [here stringByAppendingPathComponent:@"Me.app"], *in = [app stringByAppendingPathComponent:@"Contents/MacOS"], *folder = [here stringByAppendingPathComponent:@"witness"];
        [f removeItemAtPath:here error:nil]; [f createDirectoryAtPath:in withIntermediateDirectories:YES attributes:nil error:nil]; [f createDirectoryAtPath:folder withIntermediateDirectories:YES attributes:nil error:nil];
        [f copyItemAtPath:NSBundle.mainBundle.executablePath ?: @(argv[0]) toPath:[in stringByAppendingPathComponent:@"Me"] error:nil];
        [@{@"CFBundleExecutable" : @"Me", @"CFBundleIdentifier" : @"org.example.explore-me", @"CFBundleName" : @"Me", @"CFBundlePackageType" : @"APPL"} writeToFile:[app stringByAppendingPathComponent:@"Contents/Info.plist"] atomically:YES];
        [@"{\"most\": 90, \"seconds\": 40}" writeToFile:[folder stringByAppendingPathComponent:@"explore.json"] atomically:YES encoding:NSUTF8StringEncoding error:nil];
        const char *lib = getenv("WITNESS_LIB") ?: argc > 1 ? argv[1] : "witness.dylib"; NSString *copy = [folder stringByAppendingPathComponent:@"witness.dylib"]; [f copyItemAtPath:@(lib) toPath:copy error:nil];
        // macOS only lets an app come to the front that was opened as from the Finder (OPEN=1); a program started by another one stays behind, and a window that is never in front ignores some clicks.
        NSTask *t = [[NSTask alloc] init]; BOOL open = getenv("OPEN") != NULL; t.launchPath = open ? @"/usr/bin/open" : [in stringByAppendingPathComponent:@"Me"]; NSMutableDictionary *e = [NSProcessInfo.processInfo.environment mutableCopy];
        if (open) t.arguments = @[ @"-W", @"-n", @"--env", [@"DYLD_INSERT_LIBRARIES=" stringByAppendingString:copy], @"--env", [@"WITNESS=" stringByAppendingString:folder], app ]; else { e[@"DYLD_INSERT_LIBRARIES"] = copy; e[@"WITNESS"] = folder; }
        t.environment = e; [t launch];
        sleep(3); [@"explore explore.json" writeToFile:[folder stringByAppendingPathComponent:@"1.ask"] atomically:YES encoding:NSUTF8StringEncoding error:nil];
        NSString *said = nil; for (int i = 0; i < 500 && t.isRunning; i++) { usleep(100000); said = [NSString stringWithContentsOfFile:[folder stringByAppendingPathComponent:@"explored.jsonl"] encoding:NSUTF8StringEncoding error:nil]; if ([said rangeOfString:@"{\"end\":"].length) break; }
        printf("%s\n", said.UTF8String ?: "nothing was said"); fflush(stdout); if (t.isRunning) { if (open) system("pkill -9 -x Me"); else kill(t.processIdentifier, SIGKILL); }
    }
    return 0;
}

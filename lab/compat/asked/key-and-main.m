#import <Cocoa/Cocoa.h>
static NSMutableArray *log_; static void later(double ns, void (^b)(void)) { NSTimer *t = [NSTimer timerWithTimeInterval:ns / 1e9 repeats:NO block:^(NSTimer *x) { b(); }]; [NSRunLoop.mainRunLoop addTimer:t forMode:NSRunLoopCommonModes]; }
@interface W : NSWindow @end
@implementation W
- (void)becomeKeyWindow { [log_ addObject:[self.title stringByAppendingString:@"+key"]]; [super becomeKeyWindow]; } - (void)resignKeyWindow { [log_ addObject:[self.title stringByAppendingString:@"-key"]]; [super resignKeyWindow]; } - (void)becomeMainWindow { [log_ addObject:[self.title stringByAppendingString:@"+main"]]; [super becomeMainWindow]; } - (void)resignMainWindow { [log_ addObject:[self.title stringByAppendingString:@"-main"]]; [super resignMainWindow]; }
@end
@interface P : NSPanel @end
@implementation P
- (void)becomeKeyWindow { [log_ addObject:[self.title stringByAppendingString:@"+key"]]; [super becomeKeyWindow]; } - (void)resignKeyWindow { [log_ addObject:[self.title stringByAppendingString:@"-key"]]; [super resignKeyWindow]; }
@end
static NSString *name(NSWindow *w) { return w ? w.title.length ? w.title : NSStringFromClass(w.class) : @"none"; }
static NSWindow *win(NSString *t, Class c, int mask) { static int n; NSWindow *w = [[c alloc] initWithContentRect:NSMakeRect(100 + 30 * n++, 100, 300, 200) styleMask:mask backing:2 defer:NO]; w.releasedWhenClosed = NO; w.title = t; return w; }
static NSMutableArray *steps; static NSMutableArray *names;
static void step(NSString *n, void (^b)(void)) { [names addObject:n]; [steps addObject:[b copy]]; }
static void go(int i) { if (i == steps.count) { printf("done\n"); exit(0); } [log_ removeAllObjects]; ((void (^)(void))steps[i])(); NSString *now = [NSString stringWithFormat:@"key %@ main %@", name(NSApp.keyWindow), name(NSApp.mainWindow)]; later(5e8, ^{ NSString *later = [NSString stringWithFormat:@"key %@ main %@", name(NSApp.keyWindow), name(NSApp.mainWindow)]; printf("%s: %s; at once %s [%s]\n", [names[i] UTF8String], later.UTF8String, now.UTF8String, [[log_ componentsJoinedByString:@" "] UTF8String]); go(i + 1); }); }
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; NSApp.activationPolicy = 0; log_ = [NSMutableArray new]; steps = [NSMutableArray new]; names = [NSMutableArray new]; NSMenu *bar = [NSMenu new]; [bar addItemWithTitle:@"A" action:nil keyEquivalent:@""].submenu = [NSMenu new]; NSApp.mainMenu = bar;
 NSWindow *a = win(@"a", W.class, 15), *b = win(@"b", W.class, 15), *c = win(@"c", W.class, 15), *p = win(@"p", P.class, 15), *t = win(@"t", P.class, 15 | 16); ((NSPanel *)t).becomesKeyOnlyIfNeeded = YES; __block NSAlert *al; __block long said;
 step(@"a, b, c in front", ^{ [a makeKeyAndOrderFront:nil]; [b makeKeyAndOrderFront:nil]; [c makeKeyAndOrderFront:nil]; }); step(@"a orderFront only", ^{ [a orderFront:nil]; }); step(@"a makeKeyWindow", ^{ [a makeKeyWindow]; }); step(@"a ordered out", ^{ [a orderOut:nil]; }); step(@"c closed", ^{ [c close]; }); step(@"b closed", ^{ [b close]; });
 step(@"a orderFront when alone", ^{ [a orderFront:nil]; }); step(@"a in front", ^{ [a makeKeyAndOrderFront:nil]; }); step(@"p orderFront", ^{ [p orderFront:nil]; }); step(@"p in front with keys", ^{ [p makeKeyAndOrderFront:nil]; }); step(@"p closed", ^{ [p close]; }); step(@"tool panel orderFront", ^{ [t orderFront:nil]; }); step(@"tool panel makeKeyAndOrderFront", ^{ [t makeKeyAndOrderFront:nil]; }); step(@"tool panel ordered out", ^{ [t orderOut:nil]; });
 step(@"b behind", ^{ [b orderBack:nil]; }); step(@"b front, keys stay", ^{ [b orderFront:nil]; }); step(@"makeMainWindow b", ^{ [b makeMainWindow]; }); step(@"b makeKey", ^{ [b makeKeyWindow]; });
 step(@"alert aborted", ^{ al = [NSAlert new]; al.messageText = @"m"; later(3e8, ^{ printf("  during: key %s main %s\n", name(NSApp.keyWindow).UTF8String, name(NSApp.mainWindow).UTF8String); [NSApp abortModal]; }); said = [al runModal]; printf("  answer %ld, visible %d\n", said, al.window.visible); });
 step(@"alert stopped", ^{ al = [NSAlert new]; al.messageText = @"m"; later(3e8, ^{ [NSApp stopModalWithCode:7]; }); said = [al runModal]; printf("  answer %ld, visible %d\n", said, al.window.visible); });
 step(@"alert's button", ^{ al = [NSAlert new]; al.messageText = @"m"; [al addButtonWithTitle:@"One"]; later(3e8, ^{ [al.buttons[0] performClick:nil]; }); said = [al runModal]; printf("  answer %ld, visible %d\n", said, al.window.visible); });
 step(@"own window modal, stopped", ^{ [c center]; later(3e8, ^{ [NSApp stopModal]; }); [NSApp runModalForWindow:c]; printf("  visible %d\n", c.visible); }); step(@"c closed again", ^{ [c close]; }); step(@"everything out", ^{ [a orderOut:nil]; [b orderOut:nil]; }); step(@"hide and show", ^{ [a makeKeyAndOrderFront:nil]; [NSApp hide:nil]; }); step(@"shown", ^{ [NSApp unhide:nil]; });
 later(1e9, ^{ go(0); }); [NSApp activateIgnoringOtherApps:YES]; [NSApp run]; } }

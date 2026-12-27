// When do the items that AppKit adds to an application's menus come in: before or after the application is told that it is about to finish launching, and that it has; at once when the main menu is set later; and into a menu that is put into the main menu later? menu-additions-when CASE
#import <Cocoa/Cocoa.h>
#include <stdio.h>
static NSMenu *bar(void) {
    NSMenu *b = [[NSMenu alloc] initWithTitle:@"bar"];
    NSMenu *a = [[NSMenu alloc] initWithTitle:@"App"]; [b addItemWithTitle:@"App" action:NULL keyEquivalent:@""].submenu = a; [a addItemWithTitle:@"Preferences…" action:@selector(prefs:) keyEquivalent:@","];
    NSMenu *f = [[NSMenu alloc] initWithTitle:@"File"]; [b addItemWithTitle:@"File" action:NULL keyEquivalent:@""].submenu = f; [f addItemWithTitle:@"Close" action:@selector(performClose:) keyEquivalent:@"w"];
    NSMenu *e = [[NSMenu alloc] initWithTitle:@"Edit"]; [b addItemWithTitle:@"Edit" action:NULL keyEquivalent:@""].submenu = e; [e addItemWithTitle:@"Copy" action:@selector(copy:) keyEquivalent:@"c"];
    return b;
}
static void say(const char *what) { NSMenu *b = NSApp.mainMenu; printf("%s:", what); for (NSMenuItem *i in b.itemArray) printf(" %s %d", i.title.UTF8String, (int)i.submenu.numberOfItems); if (b.numberOfItems) printf(", first item \"%s\"", [b itemAtIndex:0].submenu.numberOfItems ? [[b itemAtIndex:0].submenu itemAtIndex:0].title.UTF8String : ""); printf("\n"); }
@interface D : NSObject <NSApplicationDelegate>
@end
static NSString *c;
@implementation D
- (void)applicationWillFinishLaunching:(NSNotification *)n { say("told that it will finish"); if ([c isEqual:@"set in will"]) { NSApp.mainMenu = bar(); say("set there"); } }
- (void)applicationDidFinishLaunching:(NSNotification *)n { say("told that it has finished"); if ([c isEqual:@"set in did"]) { NSApp.mainMenu = bar(); say("set there"); } }
@end
int main(int argc, char **argv) { @autoreleasepool {
    c = argc > 1 ? @(argv[1]) : @""; printf("== %s\n", c.UTF8String); [NSApplication sharedApplication]; NSApp.activationPolicy = NSApplicationActivationPolicyProhibited; D *d = [D new]; NSApp.delegate = d;
    if ([c isEqual:@"set before"] || [c isEqual:@"menu later"] || [c isEqual:@"item later"]) NSApp.mainMenu = bar();
    if ([c isEqual:@"menu later"]) [NSApp.mainMenu removeItemAtIndex:2];
    say("before launching"); [NSApp finishLaunching]; say("finishLaunching came back");
    NSDate *end = [NSDate dateWithTimeIntervalSinceNow:0.4]; NSEvent *e; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; say("a moment later");
    if ([c isEqual:@"set twice"]) { NSApp.mainMenu = bar(); say("set later"); NSMenu *m = NSApp.mainMenu; NSApp.mainMenu = nil; NSApp.mainMenu = m; say("taken away and set again"); NSApp.mainMenu = m; say("set to the same"); }
    if ([c isEqual:@"menu later"]) { NSMenu *x = [bar() itemAtIndex:2].submenu; NSMenuItem *i = [NSApp.mainMenu addItemWithTitle:@"Edit" action:NULL keyEquivalent:@""]; i.submenu = x; say("Edit put in later"); end = [NSDate dateWithTimeIntervalSinceNow:0.4]; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; say("a moment later"); [x update]; say("updated"); }
    if ([c isEqual:@"item later"]) { NSMenu *f = [NSApp.mainMenu itemAtIndex:1].submenu; [f addItemWithTitle:@"Close Window" action:@selector(performClose:) keyEquivalent:@"W"]; [[NSApp.mainMenu itemAtIndex:0].submenu addItemWithTitle:@"Preferences…" action:@selector(x:) keyEquivalent:@""]; say("another Close put in"); end = [NSDate dateWithTimeIntervalSinceNow:0.4]; while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:end inMode:NSDefaultRunLoopMode dequeue:YES])) [NSApp sendEvent:e]; say("a moment later"); [f update]; say("updated"); }
} return 0; }

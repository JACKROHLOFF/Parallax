// The items of a pop-up button (action, target, state), the window of a status item, a plain menu item, an untouched request, a zoomed window. clang -framework Cocoa
#import <objc/runtime.h>
#import <Cocoa/Cocoa.h>
@interface T : NSObject @end
@implementation T - (void)hit:(id)s { printf("  hit by %s\n", object_getClassName(s)); } - (void)item:(id)s { printf("  item by %s\n", object_getClassName(s)); } @end
static void item(const char *n, NSMenuItem *i) { printf("%s: title '%s' action %s target %s state %ld enabled %d tag %ld\n", n, i.title.UTF8String, sel_getName(i.action), i.target ? object_getClassName(i.target) : "nil", (long)i.state, i.enabled, (long)i.tag); }
int main(void) { @autoreleasepool {
    setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication]; T *t = [T new];
    for (int pulls = 0; pulls < 2; pulls++) {
        NSPopUpButton *b = [[NSPopUpButton alloc] initWithFrame:NSMakeRect(0, 0, 100, 25) pullsDown:pulls]; printf("pop-up, pulls down %d\n", pulls);
        [b addItemWithTitle:@"one"]; [b addItemsWithTitles:@[ @"two", @"three" ]]; [b insertItemWithTitle:@"first" atIndex:0]; [b.menu addItemWithTitle:@"by menu" action:NULL keyEquivalent:@""]; [b.menu addItemWithTitle:@"own" action:@selector(item:) keyEquivalent:@""]; b.lastItem.target = t; [b.menu addItem:[NSMenuItem separatorItem]];
        for (NSMenuItem *i in b.itemArray) item("  fresh", i);
        b.target = t; b.action = @selector(hit:); [b selectItemAtIndex:2];
        for (NSMenuItem *i in b.itemArray) item("  with action", i);
        for (int k = 1; k < 6; k++) { printf("  perform %d\n", k); [b.menu performActionForItemAtIndex:k]; printf("  selected %ld '%s'\n", (long)b.indexOfSelectedItem, b.title.UTF8String); }
        [b.itemArray[1] setAction:NULL]; item("  action taken away", b.itemArray[1]); NSMenu *m = [[NSMenu alloc] initWithTitle:@"m"]; [m addItemWithTitle:@"new" action:NULL keyEquivalent:@""]; b.menu = m; item("  a menu given", b.itemArray[0]); [b removeAllItems]; item("  no longer in it", [NSMenuItem new]);
    }
    item("-init", [[NSMenuItem alloc] init]); item("separator", [NSMenuItem separatorItem]); item("titled", [[NSMenuItem alloc] initWithTitle:@"x" action:NULL keyEquivalent:@""]);
    NSMutableURLRequest *r = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://localhost/"]]; printf("headers %s\n", r.allHTTPHeaderFields.description.UTF8String); r.HTTPMethod = @"GET"; printf("after the method %s\n", r.allHTTPHeaderFields.description.UTF8String);
    r = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://localhost/"]]; r.HTTPBody = [NSData data]; printf("after a body %s\n", r.allHTTPHeaderFields.description.UTF8String); r = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://localhost/"]]; r.HTTPShouldHandleCookies = NO; printf("after cookies %s\n", r.allHTTPHeaderFields.description.UTF8String);
    r = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://localhost/"]]; [r setValue:nil forHTTPHeaderField:@"X"]; printf("after a nil value %s\n", r.allHTTPHeaderFields.description.UTF8String); r.timeoutInterval = 3; r.cachePolicy = 1; printf("timeout, policy %s\n", r.allHTTPHeaderFields.description.UTF8String);
    r = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://localhost/"]]; r.timeoutInterval = 3; r.cachePolicy = 1; printf("only timeout and policy %s\n", r.allHTTPHeaderFields.description.UTF8String);
    NSStatusItem *s = [[NSStatusBar systemStatusBar] statusItemWithLength:-1]; s.button.title = @"abc"; NSWindow *w = s.button.window; printf("status window %s style %lu behaviour %lu level %ld key %d main %d opaque %d shadow %d title '%s' height %g\n", object_getClassName(w), (unsigned long)w.styleMask, (unsigned long)w.collectionBehavior, (long)w.level, w.canBecomeKeyWindow, w.canBecomeMainWindow, w.opaque, w.hasShadow, w.title.UTF8String, w.frame.size.height);
} return 0; }

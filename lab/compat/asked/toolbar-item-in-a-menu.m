// A toolbar item's menuFormRepresentation: when it is made, what changes it, and who sends the action when it is chosen.
// Build: clang -framework Cocoa toolbar-item-in-a-menu.m
#import <Cocoa/Cocoa.h>
@interface T : NSObject @end
@implementation T
- (void)hit:(id)sender { printf("  action from %s\n", [NSStringFromClass([sender class]) UTF8String]); }
- (BOOL)validateToolbarItem:(NSToolbarItem *)i { printf("  validateToolbarItem\n"); return YES; }
- (BOOL)validateMenuItem:(NSMenuItem *)i { printf("  validateMenuItem\n"); return YES; }
@end
static void show(const char *when, NSToolbarItem *i) {
    NSMenuItem *m = i.menuFormRepresentation;
    printf("%s: title '%s' action %s target %s image %s enabled %d hidden %d tag %ld tooltip %s submenu %d\n", when, m.title.UTF8String, m.action ? sel_getName(m.action) : "none", m.target == i ? "item" : m.target ? "other" : "nil",
           m.image ? m.image == i.image ? "the item's" : NSEqualSizes(m.image.size, NSZeroSize) ? "empty" : [NSStringFromSize(m.image.size) UTF8String] : "nil", m.enabled, m.hidden, (long)m.tag, m.toolTip.UTF8String ?: "nil", m.hasSubmenu);
}
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        [NSApplication sharedApplication]; T *t = [[T alloc] init];
        NSToolbarItem *i = [[NSToolbarItem alloc] initWithItemIdentifier:@"One"];
        show("fresh", i); i.label = @"One"; show("label", i); i.paletteLabel = @"Palette"; show("palette label", i); i.image = [NSImage imageNamed:NSImageNameActionTemplate]; show("image", i);
        i.toolTip = @"tip"; show("tooltip", i); i.tag = 7; show("tag", i); i.enabled = NO; show("disabled", i); i.enabled = YES; show("enabled", i); i.label = @"Two"; show("second label", i);
        i.target = t; i.action = @selector(hit:); show("target", i);
        NSMenuItem *m = i.menuFormRepresentation; printf("chosen:\n"); [NSApp sendAction:m.action to:m.target from:m];
        NSMenu *menu = [[NSMenu alloc] initWithTitle:@""]; [menu addItem:[m copy]]; printf("in a menu:\n"); [menu update]; printf("  enabled %d\n", [menu itemAtIndex:0].enabled); [menu performActionForItemAtIndex:0];
        i.menuFormRepresentation = nil; show("set to nil", i);
        NSMenuItem *own = [[NSMenuItem alloc] initWithTitle:@"own" action:@selector(hit:) keyEquivalent:@""]; i.menuFormRepresentation = own; show("own", i); i.label = @"Three"; show("own after label", i); printf("the same: %d\n", i.menuFormRepresentation == own);
        NSToolbarItem *v = [[NSToolbarItem alloc] initWithItemIdentifier:@"V"]; v.label = @"View"; v.view = [[NSButton alloc] initWithFrame:NSMakeRect(0, 0, 40, 20)]; show("with a view", v); v.target = t; v.action = @selector(hit:); m = v.menuFormRepresentation; printf("chosen:\n"); [NSApp sendAction:m.action to:m.target from:m];
        NSButton *b = [NSButton buttonWithTitle:@"B" target:t action:@selector(hit:)]; NSToolbarItem *w = [[NSToolbarItem alloc] initWithItemIdentifier:@"W"]; w.label = @"W"; w.view = b; show("with a button that acts", w); m = w.menuFormRepresentation; printf("chosen:\n"); [NSApp sendAction:m.action to:m.target from:m];
        for (NSString *n in @[NSToolbarSpaceItemIdentifier, NSToolbarFlexibleSpaceItemIdentifier, NSToolbarPrintItemIdentifier, NSToolbarShowColorsItemIdentifier]) { NSToolbarItem *s = [[NSToolbarItem alloc] initWithItemIdentifier:n]; show(n.UTF8String, s); }
    }
    return 0;
}

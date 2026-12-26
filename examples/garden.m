// garden.m: a small application to try Parallax on. It does one thing of each kind that the explorer can see.
// Built by "python3 -m parallax build examples/garden.m", with the same few declarations as the explorer.
#include "cocoa.h"

@interface Garden : NSObject {
    NSTextField *_count;
    NSWindow *_seeds;
    int _plants;
}
@end

static NSButton *button(NSString *title, double x, double y, id target, SEL action) {
    NSButton *b = [[NSButton alloc] initWithFrame: (NSRect){{x, y}, {120, 28}}];
    [b setTitle: title];
    [b setBezelStyle: 1];
    [b setTarget: target];
    [b setAction: action];
    return b;
}

static NSMenuItem *item(NSMenu *menu, NSString *title, id target, SEL action) {
    NSMenuItem *i = [[NSMenuItem alloc] initWithTitle: title action: action keyEquivalent: @""];
    [i setTarget: target];
    [menu addItem: i];
    return i;
}

static NSWindow *window(NSString *title, double width, double height) {
    NSWindow *w = [[NSWindow alloc] initWithContentRect: (NSRect){{200, 200}, {width, height}} styleMask: 3 backing: 2 defer: NO];
    [w setTitle: title];
    [w setReleasedWhenClosed: NO];
    return w;
}

@implementation Garden
- (id)init {
    self = [super init];
    NSMenu *bar = [[NSMenu alloc] initWithTitle: @""], *own = [[NSMenu alloc] initWithTitle: @"Garden"], *plant = [[NSMenu alloc] initWithTitle: @"Plant"];
    [item(bar, @"Garden", nil, 0) setSubmenu: own];
    [item(bar, @"Plant", nil, 0) setSubmenu: plant];
    item(own, @"About the Garden", self, @selector(about:));
    item(own, @"Quit", nil, @selector(terminate:));
    item(plant, @"Choose Seeds…", self, @selector(seeds:));
    item(plant, @"Water Daily", self, @selector(daily:));
    [[NSApplication sharedApplication] setMainMenu: bar];

    NSWindow *w = window(@"Garden", 300, 140);
    _count = [[NSTextField alloc] initWithFrame: (NSRect){{20, 90}, {260, 24}}];
    [_count setEditable: NO];
    [_count setStringValue: @"nothing planted"];
    [[w contentView] addSubview: _count];
    [[w contentView] addSubview: button(@"Plant one", 20, 40, self, @selector(plant:))];
    [[w contentView] addSubview: button(@"Clear", 160, 40, self, @selector(clear:))];
    [w makeKeyAndOrderFront: nil];
    return self;
}

- (void)plant:(id)sender {
    _plants++;
    [_count setStringValue: _plants == 1 ? @"one plant" : _plants == 2 ? @"two plants" : @"many plants"];
}

- (void)daily:(NSMenuItem *)sender {
    [sender setState: ![sender state]];
    [_count setStringValue: [sender state] ? @"watered daily" : @"dry"];
}

- (void)seeds:(id)sender {
    if (!_seeds) {
        _seeds = window(@"Seeds", 280, 100);
        [[_seeds contentView] addSubview: button(@"Sunflower", 20, 30, self, @selector(plant:))];
        NSButton *box = button(@"In a pot", 150, 30, nil, 0);
        [box setButtonType: 3];
        [[_seeds contentView] addSubview: box];
    }
    [_seeds makeKeyAndOrderFront: nil];
}

- (void)clear:(id)sender {
    NSAlert *a = [NSAlert new];
    [a setMessageText: @"Pull out all plants?"];
    [a addButtonWithTitle: @"Pull out"];
    [a addButtonWithTitle: @"Leave"];
    if ([a runModal] == 1000) _plants = 0, [_count setStringValue: @"nothing planted"];
    [a release];
}

- (void)about:(id)sender {
    NSWindow *w = window(@"About the Garden", 240, 80);
    [w makeKeyAndOrderFront: nil];
}
@end

int main(void) {
    void *pool = objc_autoreleasePoolPush();
    NSApplication *app = [NSApplication sharedApplication];
    [app setActivationPolicy: 0];
    [Garden new];
    [app activateIgnoringOtherApps: YES];
    [app run];
    objc_autoreleasePoolPop(pool);
    return 0;
}

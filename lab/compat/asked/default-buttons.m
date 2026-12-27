// Toolkits that draw their own text (Qt) ask the cell of a push button for its bezel alone, with the view that is painted, and write white on a default button. So a button
// whose key equivalent is Return has the accent-colored bezel in a key window also when it is drawn that way, before the window made it its default button.
// https://developer.apple.com/documentation/appkit/nsbuttoncell/drawbezel(withframe:in:) and .../nsbutton/keyequivalent
// CFLAGS: -framework AppKit
// clang -framework AppKit default-buttons.m -o default-buttons && ./default-buttons > default-buttons.macos   (needs its window in front; FAIL only means: not what we took for true)
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;

static BOOL isBlue(NSView *view, NSButton *button, const char *what, BOOL wanted) {
    NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes: NULL pixelsWide: 120 pixelsHigh: 40 bitsPerSample: 8 samplesPerPixel: 4 hasAlpha: YES
                                                                      isPlanar: NO colorSpaceName: NSCalibratedRGBColorSpace bytesPerRow: 0 bitsPerPixel: 0];
    [NSGraphicsContext saveGraphicsState];
    [NSGraphicsContext setCurrentContext: [NSGraphicsContext graphicsContextWithBitmapImageRep: rep]];
    [button setFrame: NSMakeRect(10, 5, 100, 32)];
    [view addSubview: button];
    [[button cell] drawBezelWithFrame: NSMakeRect(10, 5, 100, 32) inView: view];
    [button removeFromSuperviewWithoutNeedingDisplay];
    [NSGraphicsContext restoreGraphicsState];
    NSColor *color = [[rep colorAtX: 60 y: 20] colorUsingColorSpace: [NSColorSpace deviceRGBColorSpace]];
    BOOL blue = [color alphaComponent] > 0.5 && [color blueComponent] - [color redComponent] > 0.2;
    printf("%s%s: %.2f %.2f %.2f %.2f\n", blue == wanted ? "" : "FAIL: ", what, [color redComponent], [color greenComponent], [color blueComponent], [color alphaComponent]);
    failures += blue != wanted;
    return blue;
}

int main(void) {
    NSAutoreleasePool *pool = [NSAutoreleasePool new];
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular];
    [NSApp finishLaunching];
    NSPanel *window = [[NSPanel alloc] initWithContentRect: NSMakeRect(100, 100, 300, 200) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    [NSApp activateIgnoringOtherApps: YES];
    [window makeKeyAndOrderFront: nil];
    NSDate *end = [NSDate dateWithTimeIntervalSinceNow: 3];
    while (![window isKeyWindow] && [end timeIntervalSinceNow] > 0)
        [NSApp sendEvent: [NSApp nextEventMatchingMask: NSEventMaskAny untilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05] inMode: NSDefaultRunLoopMode dequeue: YES]];
    printf("key %d\n", [window isKeyWindow]);

    NSButton *button = [[NSButton alloc] initWithFrame: NSMakeRect(10, 5, 100, 32)];
    [button setButtonType: NSButtonTypeMomentaryLight];
    [button setBezelStyle: NSBezelStyleRounded];
    [button setTitle: @""];
    isBlue([window contentView], button, "an ordinary button", NO);
    [button setKeyEquivalent: @"\r"];
    isBlue([window contentView], button, "a default button", YES);
    [button setWantsLayer: YES];
    isBlue([window contentView], button, "a default button with a layer", YES);
    [button setKeyEquivalent: @""];
    isBlue([window contentView], button, "an ordinary button again", NO);
    if ([window defaultButtonCell] == [button cell]) {
        printf("FAIL: still the default button\n");
        failures++;
    }
    NSButtonType types[] = {NSButtonTypePushOnPushOff, NSButtonTypeOnOff};
    for (int i = 0; i < 2; i++) {
        [button setButtonType: types[i]];
        [button setBezelStyle: NSBezelStyleRounded];
        [button setState: NSControlStateValueOn];
        isBlue([window contentView], button, i ? "on, on-off" : "on, push on push off", YES);
        [button setState: NSControlStateValueOff];
        isBlue([window contentView], button, i ? "off, on-off" : "off, push on push off", NO);
    }
    NSWindow *other = [[NSWindow alloc] initWithContentRect: NSMakeRect(500, 100, 200, 100) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    [button setButtonType: NSButtonTypePushOnPushOff];
    [button setState: NSControlStateValueOn];
    isBlue([other contentView], button, "on, in a window that is not key", NO);
    [button setButtonType: NSButtonTypeMomentaryLight];
    [button setKeyEquivalent: @"\r"];
    isBlue([other contentView], button, "a default button in a window that is not key", NO);
    printf("%s\n", failures ? "FAILED" : "PASS");
    [pool drain];
    return failures != 0;
}

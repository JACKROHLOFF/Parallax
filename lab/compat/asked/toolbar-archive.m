// What a toolbar's archive holds (the form a nib stores it in) and what a toolbar read from an archive with a changed value says: is it shown, and what do display mode, size mode and the other settings become. And the starting frame rate of an animation, how often it steps, and what a tab view without tabs and border draws.
#import <Cocoa/Cocoa.h>
#include <stdio.h>
@interface Steps : NSAnimation { @public int n; }
@end
@implementation Steps
- (void)setCurrentProgress:(NSAnimationProgress)p { n++; [super setCurrentProgress:p]; }
@end
static NSToolbar *back(NSDictionary *change) {
    NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"tb"];
    NSKeyedArchiver *a = [[NSKeyedArchiver alloc] initRequiringSecureCoding:NO]; a.outputFormat = NSPropertyListXMLFormat_v1_0; [a encodeObject:t forKey:@"root"]; [a finishEncoding];
    NSMutableDictionary *p = [NSPropertyListSerialization propertyListWithData:a.encodedData options:NSPropertyListMutableContainers format:NULL error:NULL];
    for (NSMutableDictionary *o in p[@"$objects"]) if ([o isKindOfClass:[NSDictionary class]] && o[@"NSToolbarDisplayMode"]) {
        if (!change) { NSArray *k = [[o allKeys] sortedArrayUsingSelector:@selector(compare:)]; for (NSString *x in k) printf("  %s = %s\n", x.UTF8String, [o[x] isKindOfClass:[NSNumber class]] ? [[o[x] description] UTF8String] : "an object"); }
        else for (NSString *k in change) { if (change[k] == [NSNull null]) [o removeObjectForKey:k]; else o[k] = change[k]; }
    }
    NSKeyedUnarchiver *u = [[NSKeyedUnarchiver alloc] initForReadingFromData:[NSPropertyListSerialization dataWithPropertyList:p format:NSPropertyListBinaryFormat_v1_0 options:0 error:NULL] error:NULL]; u.requiresSecureCoding = NO;
    return [u decodeObjectForKey:@"root"];
}
static void say(const char *what, NSToolbar *t) {
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 400, 200) styleMask:15 backing:NSBackingStoreBuffered defer:YES]; CGFloat before = w.frame.size.height;
    printf("%s: alone visible %d display %d size %d customize %d autosave %d baseline %d", what, t.visible, (int)t.displayMode, (int)t.sizeMode, t.allowsUserCustomization, t.autosavesConfiguration, t.showsBaselineSeparator); w.toolbar = t;
    printf("; in a window visible %d, the window %s\n", t.visible, w.frame.size.height > before ? "grew" : "kept its height");
}
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; printf("keys of a new toolbar:\n"); back(nil);
    say("as archived", back(@{})); say("prefers not to be shown", back(@{ @"NSToolbarPrefersToBeShown": @NO })); say("without that key", back(@{ @"NSToolbarPrefersToBeShown": [NSNull null] }));
    say("no baseline", back(@{ @"NSToolbarShowsBaselineSeparator": @NO })); say("without the baseline key", back(@{ @"NSToolbarShowsBaselineSeparator": [NSNull null] })); say("icons only", back(@{ @"NSToolbarDisplayMode": @2 }));
    NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"x"]; printf("a new one: visible %d; ", t.visible); t.visible = NO; printf("hidden without a window: %d; ", t.visible); say("then", t);
    t = [[NSToolbar alloc] initWithIdentifier:@"y"]; NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 400, 200) styleMask:15 backing:NSBackingStoreBuffered defer:YES]; w.toolbar = t; t.visible = NO; NSDictionary *c = [t configurationDictionary]; printf("configuration of a hidden one:"); for (NSString *k in [[c allKeys] sortedArrayUsingSelector:@selector(compare:)]) printf(" %s=%s", k.UTF8String, [c[k] isKindOfClass:[NSNumber class]] ? [[c[k] description] UTF8String] : "…"); w.toolbar = nil; printf("; taken out: visible %d", t.visible); w.toolbar = t; printf(", in again %d\n", t.visible);
    NSToolbar *n = [[NSToolbar alloc] initWithIdentifier:@"z"]; [n setConfigurationFromDictionary:c]; printf("another, set from that configuration without a window: visible %d; ", n.visible); say("then", n);
    for (NSNumber *r in @[ @(-1), @0, @10, @30, @1000 ]) { Steps *a = [[Steps alloc] initWithDuration:0.5 animationCurve:NSAnimationLinear]; float first = a.frameRate; if (r.intValue >= 0) a.frameRate = r.floatValue; a.animationBlockingMode = NSAnimationBlocking; NSTimeInterval s = [NSDate timeIntervalSinceReferenceDate]; [a startAnimation]; s = [NSDate timeIntervalSinceReferenceDate] - s; printf("animation, rate %s (starts at %g): about %d steps in %.1f s\n", r.intValue < 0 ? "untouched" : [[r description] UTF8String], first, (a->n + 2) / 5 * 5, s); }
    @try { [[[NSAnimation alloc] initWithDuration:1 animationCurve:0] setFrameRate:-5]; printf("negative rate: taken\n"); } @catch (NSException *e) { printf("negative rate: %s: %s\n", e.name.UTF8String, e.reason.UTF8String); }
    for (int type = 0; type < 8; type++) for (int on = 0; on < 2; on++) {
        NSTabView *v = [[NSTabView alloc] initWithFrame:NSMakeRect(0, 0, 120, 90)]; if (type == 5 || type == 7) continue; if (!on && type == 0) printf("tab view starts with drawsBackground %d\n", v.drawsBackground);
        v.tabViewType = (NSTabViewType)type; v.drawsBackground = on; NSBitmapImageRep *b = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:120 pixelsHigh:90 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
        NSGraphicsContext *g = [NSGraphicsContext graphicsContextWithBitmapImageRep:b]; [NSGraphicsContext saveGraphicsState]; NSGraphicsContext.currentContext = g; [v drawRect:v.bounds]; [g flushGraphics]; [NSGraphicsContext restoreGraphicsState]; NSColor *m = [b colorAtX:60 y:45]; int any = 0; for (int y = 0; y < 90; y++) for (int x = 0; x < 120; x++) any += [b colorAtX:x y:y].alphaComponent > 0;
        printf("tab view type %d, background %d: middle has alpha %.2f, %s\n", type, on, m.alphaComponent, any ? "something is drawn" : "nothing is drawn");
    }
    for (int type = 4; type < 7; type += 2) for (int on = 0; on < 2; on++) {
        NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 200, 160) styleMask:15 backing:NSBackingStoreBuffered defer:NO]; w.appearance = [NSAppearance appearanceNamed:NSAppearanceNameAqua]; w.backgroundColor = [NSColor colorWithSRGBRed:1 green:0 blue:0 alpha:1];
        NSTabView *v = [[NSTabView alloc] initWithFrame:NSMakeRect(40, 30, 120, 90)]; NSTabViewItem *i = [[NSTabViewItem alloc] initWithIdentifier:@"a"]; i.view = [[NSView alloc] init]; [v addTabViewItem:i]; v.tabViewType = (NSTabViewType)type; v.drawsBackground = on; [w.contentView addSubview:v]; [w orderFront:nil]; [w display];
        NSView *frame = w.contentView.superview; NSBitmapImageRep *b = [frame bitmapImageRepForCachingDisplayInRect:frame.bounds]; [frame cacheDisplayInRect:frame.bounds toBitmapImageRep:b]; double k = b.pixelsHigh / frame.bounds.size.height;
        NSColor *m = [[b colorAtX:100 * k y:(frame.bounds.size.height - 75) * k] colorUsingColorSpace:NSColorSpace.sRGBColorSpace], *o = [[b colorAtX:10 * k y:(frame.bounds.size.height - 10) * k] colorUsingColorSpace:NSColorSpace.sRGBColorSpace];
        printf("in a red window, tab view type %d, background %d: inside %.2f %.2f %.2f, beside it %.2f %.2f %.2f\n", type, on, m.redComponent, m.greenComponent, m.blueComponent, o.redComponent, o.greenComponent, o.blueComponent); [w orderOut:nil];
    }
} return 0; }

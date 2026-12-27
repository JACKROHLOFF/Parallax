// SDK: 26.0
// frameworks: AppKit
#import <AppKit/AppKit.h>
@interface T : NSObject <NSToolbarDelegate>
@end
@implementation T
- (NSToolbarItem *) toolbar: (NSToolbar *) t itemForItemIdentifier: (NSString *) i willBeInsertedIntoToolbar: (BOOL) f {
    NSToolbarItem *item = [[[NSToolbarItem alloc] initWithItemIdentifier: i] autorelease];
    [item setLabel: i]; [item setImage: [NSImage imageWithSystemSymbolName: [i isEqual: @"Add"] ? @"plus" : [i isEqual: @"Trash"] ? @"trash" : @"star" accessibilityDescription: nil]];
    [item setTarget: self]; [item setAction: @selector(description)]; return item;
}
- (NSArray *) toolbarDefaultItemIdentifiers: (NSToolbar *) t { return @[ @"Add", @"Star", NSToolbarFlexibleSpaceItemIdentifier, @"Trash" ]; }
- (NSArray *) toolbarAllowedItemIdentifiers: (NSToolbar *) t { return [self toolbarDefaultItemIdentifiers: t]; }
@end
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: 0]; [NSApp finishLaunching]; [NSApp activateIgnoringOtherApps: YES];
    NSMutableArray *all = [NSMutableArray array]; T *t = [T new];
    for (int i = 0; i < 6; i++) {
        BOOL side = i == 4;
        NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(40 + 400 * (i % 3), 420 - 330 * (i / 3), 380, 200) styleMask: 15 | (side ? NSWindowStyleMaskFullSizeContentView : 0) backing: 2 defer: NO];
        [w setTitle: @"Documents"];
        if (i == 5) [w setSubtitle: @"12 files"];
        if (side) { NSSplitViewController *s = [NSSplitViewController new]; for (int k = 0; k < 2; k++) { NSViewController *v = [NSViewController new];
              NSScrollView *sc = [[NSScrollView alloc] initWithFrame: NSMakeRect(0,0,k ? 240 : 140,200)]; NSTextView *tv = [[NSTextView alloc] initWithFrame: NSMakeRect(0,0,k ? 240 : 140,200)]; [tv setString: k ? @"First line of the text\nSecond line\nThird" : @"Inbox\nSent\nDrafts"]; [sc setDocumentView: tv]; [v setView: sc];
              [s addSplitViewItem: k ? [NSSplitViewItem splitViewItemWithViewController: v] : [NSSplitViewItem sidebarWithViewController: v]]; }
              [w setContentViewController: s]; [w setContentSize: NSMakeSize(380, 200)]; }
        if (i) { NSToolbar *b = [[NSToolbar alloc] initWithIdentifier: [NSString stringWithFormat: @"b%d", i]]; [b setDelegate: t]; [w setToolbarStyle: i == 1 ? 1 : i == 2 ? 2 : i == 3 ? 4 : 3]; [w setToolbar: b]; }
        if (!side) { NSButton *b = [NSButton buttonWithTitle: @"Press me" target: nil action: NULL]; [b setFrameOrigin: NSMakePoint(20, 20)]; [[w contentView] addSubview: b]; }
        [w makeKeyAndOrderFront: nil]; [all addObject: w];
    }
    for (int i = 0; i < 20; i++) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]];
    CGContextRef sheet = CGBitmapContextCreate(NULL, 2400, 1160, 8, 9600, CGColorSpaceCreateDeviceRGB(), kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
    CGContextSetRGBFillColor(sheet, 0.35, 0.5, 0.65, 1); CGContextFillRect(sheet, CGRectMake(0, 0, 2400, 1160));
    for (int i = 0; i < 6; i++) { NSWindow *w = [all objectAtIndex: i]; [w makeKeyAndOrderFront: nil]; for (int k = 0; k < 6; k++) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]];
        CGImageRef one = CGWindowListCreateImage(CGRectNull, kCGWindowListOptionIncludingWindow, (CGWindowID) [w windowNumber], kCGWindowImageBoundsIgnoreFraming);
        CGFloat k = 760.0 / CGImageGetWidth(one); CGContextDrawImage(sheet, CGRectMake(20 + 790 * (i % 3), 1140 - 560 * (i / 3) - k * CGImageGetHeight(one), 760, k * CGImageGetHeight(one)), one); }
    CGImageRef im = CGBitmapContextCreateImage(sheet);
    NSData *d = [[[[NSBitmapImageRep alloc] initWithCGImage: im] autorelease] representationUsingType: NSBitmapImageFileTypePNG properties: @{}];
    NSString *s = [d base64EncodedStringWithOptions: 0];
    for (NSUInteger i = 0; i < [s length]; i += 2000) printf("B64 %s\n", [[s substringWithRange: NSMakeRange(i, MIN(2000, [s length] - i))] UTF8String]);
} return 0; }

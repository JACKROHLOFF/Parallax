// frameworks: AppKit
// The windows that AppKit makes itself, on one sheet: open, save, colour, font, about, alert.
#import <AppKit/AppKit.h>
static void spin(int n) { for (int i = 0; i < n; i++) [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05]]; }
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp setActivationPolicy: 0]; [NSApp finishLaunching]; [NSApp activateIgnoringOtherApps: YES];
    CGContextRef sheet = CGBitmapContextCreate(NULL, 2400, 1400, 8, 9600, CGColorSpaceCreateDeviceRGB(), kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
    CGContextSetRGBFillColor(sheet, 0.35, 0.5, 0.65, 1); CGContextFillRect(sheet, CGRectMake(0, 0, 2400, 1400));
    for (int i = 0; i < 6; i++) {
        NSWindow *w = nil;
        if (i == 0) { NSOpenPanel *p = [NSOpenPanel openPanel]; [p setDirectoryURL: [NSURL fileURLWithPath: @"/System/Library"]]; [p beginWithCompletionHandler: ^(NSModalResponse r) {}]; w = p; }
        if (i == 1) { NSSavePanel *p = [NSSavePanel savePanel]; [p setNameFieldStringValue: @"Letter.txt"]; [p beginWithCompletionHandler: ^(NSModalResponse r) {}]; w = p; }
        if (i == 2) { w = [NSColorPanel sharedColorPanel]; [w orderFront: nil]; }
        if (i == 3) { w = [[NSFontManager sharedFontManager] fontPanel: YES]; [w orderFront: nil]; }
        if (i == 4) { [NSApp orderFrontStandardAboutPanelWithOptions: @{ @"ApplicationName": @"Example", @"ApplicationVersion": @"1.2", @"Copyright": @"Copyright of somebody" }]; w = [[NSApp windows] lastObject]; }
        if (i == 5) { NSAlert *a = [[NSAlert alloc] init]; [a setMessageText: @"Delete the file?"]; [a setInformativeText: @"It cannot be brought back."]; [a addButtonWithTitle: @"Delete"]; [a addButtonWithTitle: @"Cancel"]; [a layout]; w = [a window]; [w orderFront: nil]; }
        spin(12);
        CGImageRef one = CGWindowListCreateImage(CGRectNull, kCGWindowListOptionIncludingWindow, (CGWindowID) [w windowNumber], kCGWindowImageBoundsIgnoreFraming);
        printf("%d %s %s style %lx\n", i, [NSStringFromClass([w class]) UTF8String], [NSStringFromRect([w frame]) UTF8String], (unsigned long) [w styleMask]);
        if (one != NULL) { CGFloat k = MIN(760.0 / CGImageGetWidth(one), 640.0 / CGImageGetHeight(one)); CGContextDrawImage(sheet, CGRectMake(20 + 790 * (i % 3), 1380 - 690 * (i / 3) - k * CGImageGetHeight(one), k * CGImageGetWidth(one), k * CGImageGetHeight(one)), one); }
        [w orderOut: nil];
    }
    CGImageRef im = CGBitmapContextCreateImage(sheet);
    NSData *d = [[[[NSBitmapImageRep alloc] initWithCGImage: im] autorelease] representationUsingType: NSBitmapImageFileTypePNG properties: @{}];
    NSString *s = [d base64EncodedStringWithOptions: 0];
    for (NSUInteger i = 0; i < [s length]; i += 2000) printf("B64 %s\n", [[s substringWithRange: NSMakeRange(i, MIN(2000, [s length] - i))] UTF8String]);
} return 0; }

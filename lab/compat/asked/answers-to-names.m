// CFLAGS: -framework AppKit -framework QuartzCore
// clang -framework AppKit -framework QuartzCore answers-to-names.m -o answers-to-names && ./answers-to-names answers-to-names.txt > answers-to-names.macos
// Which of the methods that real apps send, that no public header declares and that Darling lacks, does macOS answer? A program that sends one of them without asking first ends in Darling (SDL's
// setMouseConfinementRect: ended every game). Only what -instancesRespondToSelector: says is written down, for the names in answers-to-names.txt (compat/demand/methods.py with FACTS=).
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#include <stdio.h>

int main(int argc, char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSArray *classes = @[ @"NSObject", @"NSString", @"NSArray", @"NSDictionary", @"NSData", @"NSDate", @"NSBundle", @"NSUserDefaults", @"NSFileManager", @"NSURL", @"NSURLSession", @"NSURLSessionConfiguration",
            @"NSURLRequest", @"NSMutableURLRequest", @"NSURLSessionTask", @"NSProcessInfo", @"NSNotificationCenter", @"NSThread", @"NSOperation", @"NSError", @"NSException", @"NSXPCConnection", @"NSXPCInterface", @"NSAttributedString",
            @"NSUndoManager", @"NSLocale", @"NSApplication", @"NSWindow", @"NSPanel", @"NSView", @"NSControl", @"NSButton", @"NSButtonCell", @"NSCell", @"NSTextField", @"NSTextFieldCell", @"NSTextView", @"NSText", @"NSTextStorage",
            @"NSLayoutManager", @"NSScrollView", @"NSClipView", @"NSScroller", @"NSTableView", @"NSOutlineView", @"NSTableRowView", @"NSCollectionView", @"NSSplitView", @"NSTabView", @"NSToolbar", @"NSToolbarItem", @"NSMenu", @"NSMenuItem",
            @"NSStatusBar", @"NSStatusItem", @"NSStatusBarButton", @"NSPopover", @"NSCursor", @"NSColor", @"NSFont", @"NSImage", @"NSImageView", @"NSImageRep", @"NSBitmapImageRep", @"NSEvent", @"NSScreen", @"NSWorkspace", @"NSRunningApplication",
            @"NSSavePanel", @"NSOpenPanel", @"NSAlert", @"NSVisualEffectView", @"NSAppearance", @"NSAnimationContext", @"NSViewController", @"NSWindowController", @"NSDocument", @"NSDocumentController", @"NSPasteboard", @"NSSlider",
            @"NSSegmentedControl", @"NSPopUpButton", @"NSSearchField", @"NSSwitch", @"NSStackView", @"NSOpenGLContext", @"NSOpenGLView", @"NSTrackingArea", @"NSTouchBar", @"NSUserInterfaceCompressionOptions", @"CALayer", @"CAContext",
            @"CAMetalLayer", @"CATransaction", @"CAAnimation", @"CATextLayer", @"CAShapeLayer" ];
        NSString *text = [NSString stringWithContentsOfFile: @(argc > 1 ? argv[1] : "answers-to-names.txt") encoding: NSUTF8StringEncoding error: NULL];
        for (NSString *name in [text componentsSeparatedByString: @"\n"]) {
            if (!name.length)
                continue;
            SEL s = NSSelectorFromString(name);
            NSMutableArray *who = [NSMutableArray array];
            for (NSString *c in classes) {
                Class k = NSClassFromString(c), up = [k superclass];
                if ([k instancesRespondToSelector: s] && !(up && [up instancesRespondToSelector: s])) [who addObject: [@"-" stringByAppendingString: c]];
                if ([k respondsToSelector: s] && !(up && [up respondsToSelector: s])) [who addObject: [@"+" stringByAppendingString: c]];
            }
            if (who.count)
                printf("%s\t%s\n", name.UTF8String, [who componentsJoinedByString: @" "].UTF8String);
        }
    }
    return 0;
}

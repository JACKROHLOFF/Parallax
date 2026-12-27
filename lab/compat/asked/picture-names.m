// CFLAGS: -framework AppKit
// clang -framework AppKit picture-names.m -o picture-names && ./picture-names symbols.txt > picture-names.macos      (symbols.txt: one name a line, here: cut -f3 ../symbols/asked-by-apps.tsv)
// What are the standard images and the system symbols called when nobody gave them a name? Buttons that show only a picture are known by it, to VoiceOver and to our explorer.
#import <AppKit/AppKit.h>
#include <stdio.h>

static const char *orNil(NSString *s) { return s ? s.UTF8String : "(nil)"; }

int main(int argc, char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSArray *standard = @[@"NSAddTemplate", @"NSRemoveTemplate", @"NSRefreshTemplate", @"NSRefreshFreestandingTemplate", @"NSActionTemplate", @"NSShareTemplate", @"NSStopProgressTemplate",
            @"NSStopProgressFreestandingTemplate", @"NSGoLeftTemplate", @"NSGoRightTemplate", @"NSGoBackTemplate", @"NSGoForwardTemplate", @"NSLeftFacingTriangleTemplate", @"NSRightFacingTriangleTemplate",
            @"NSHomeTemplate", @"NSBookmarksTemplate", @"NSCaution", @"NSListViewTemplate", @"NSIconViewTemplate", @"NSColumnViewTemplate", @"NSFlowViewTemplate", @"NSQuickLookTemplate", @"NSPathTemplate",
            @"NSLockLockedTemplate", @"NSLockUnlockedTemplate", @"NSEnterFullScreenTemplate", @"NSExitFullScreenTemplate", @"NSInvalidDataFreestandingTemplate", @"NSFollowLinkFreestandingTemplate",
            @"NSRevealFreestandingTemplate", @"NSBluetoothTemplate", @"NSBonjour", @"NSComputer", @"NSFolder", @"NSFolderBurnable", @"NSFolderSmart", @"NSNetwork", @"NSTrashEmpty", @"NSTrashFull", @"NSUser",
            @"NSUserAccounts", @"NSUserGroup", @"NSUserGuest", @"NSEveryone", @"NSPreferencesGeneral", @"NSAdvanced", @"NSInfo", @"NSFontPanel", @"NSColorPanel", @"NSStatusAvailable",
            @"NSStatusPartiallyAvailable", @"NSStatusUnavailable", @"NSStatusNone", @"NSMultipleDocuments", @"NSApplicationIcon", @"NSMenuOnStateTemplate", @"NSMenuMixedStateTemplate", @"NSTouchBarComposeTemplate",
            @"NSTouchBarAddTemplate", @"NSTouchBarDeleteTemplate", @"NSTouchBarSearchTemplate", @"NSTouchBarShareTemplate", @"NSTouchBarRefreshTemplate"];
        NSMutableArray *symbols = [NSMutableArray array];
        if (argc > 1)
            for (NSString *line in [[NSString stringWithContentsOfFile: @(argv[1]) encoding: NSUTF8StringEncoding error: NULL] componentsSeparatedByString: @"\n"])
                if (line.length && ![line hasPrefix: @"#"]) [symbols addObject: line];
        for (int i = 0; i < 2; i++)
            for (NSString *name in i ? symbols : standard) {
                NSImage *image = i ? [NSImage imageWithSystemSymbolName: name accessibilityDescription: nil] : [NSImage imageNamed: name];
                if (!image) { printf("%s\tno image\n", name.UTF8String); continue; }
                NSButton *button = [NSButton buttonWithImage: image target: nil action: NULL];
                printf("%s\t%s\t%s\n", name.UTF8String, orNil(image.accessibilityDescription), orNil(button.accessibilityLabel));
            }
        NSButton *help = [NSButton new]; help.bezelStyle = NSBezelStyleHelpButton; help.title = @"";
        printf("a help button\t%s\t%s\n", orNil(help.accessibilityLabel), orNil(help.accessibilityTitle));
        NSButton *text = [NSButton buttonWithTitle: @"Go" target: nil action: NULL];
        printf("a button with a title\t%s\t%s\n", orNil(text.accessibilityLabel), orNil(text.accessibilityTitle));
    }
    return 0;
}

// CFLAGS: -framework AppKit
// clang -framework AppKit picture-sizes.m -o picture-sizes && ./picture-sizes > picture-sizes.macos      (once more as an older program: picture-sizes-sdk15.macos)
// How large are the pictures that AppKit brings along, and which are templates? The height of a toolbar's row under the title bar follows from them.
#import <AppKit/AppKit.h>
#include <stdio.h>

int main(void) {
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
        for (NSString *name in standard) {
            NSImage *image = [NSImage imageNamed: name];
            if (!image) { printf("%s\tno image\n", name.UTF8String); continue; }
            NSRect a = image.alignmentRect;
            printf("%s\t%g x %g\talignment %g %g %g x %g\ttemplate %d\n", name.UTF8String, image.size.width, image.size.height, a.origin.x, a.origin.y, a.size.width, a.size.height, image.isTemplate);
        }
    }
    return 0;
}

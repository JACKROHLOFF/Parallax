#!/bin/bash
# picture.sh FOLDER 'CODE': runs CODE (Objective-C, after [NSApplication sharedApplication]) on Darling's AppKit here and saves a picture of every window that is then open, 2 seconds in all. DARK=1 in dark mode.
#   ./picture.sh /tmp/out '[[NSFontPanel sharedFontPanel] orderFront: nil];'
# It draws each window's frame view into a bitmap, so it shows what AppKit draws and not what the screen's effects add.
set -euo pipefail; out=${1:?a folder}; code=${2:?code}; mkdir -p "$out"; out=$(cd "$out" && pwd); f=$(mktemp -d)/picture.m; dark=; [[ -z ${DARK:-} ]] || dark='[NSApp setAppearance: [NSAppearance appearanceNamed: NSAppearanceNameDarkAqua]];'
cat > "$f" <<M
#import <AppKit/AppKit.h>
int main(void) { @autoreleasepool { [NSApplication sharedApplication]; $dark
$code
int n = 0; for (NSWindow *w in [NSApp windows]) if ([w isVisible]) { NSView *v = [[w contentView] superview] ?: [w contentView]; [v layoutSubtreeIfNeeded];
NSBitmapImageRep *r = [v bitmapImageRepForCachingDisplayInRect: [v bounds]]; [v cacheDisplayInRect: [v bounds] toBitmapImageRep: r];
NSString *p = [NSString stringWithFormat: @"$out/%d-%@.png", n++, [w class]]; [[r representationUsingType: NSPNGFileType properties: @{}] writeToFile: p atomically: NO]; printf("%s  %s  %s\n", [p UTF8String], [[w title] UTF8String], [NSStringFromSize([w frame].size) UTF8String]); } } return 0; }
M
"$(dirname "${BASH_SOURCE[0]}")/run.sh" "$f" 2>&1 | grep -E "^/|error|ends|raise" || true

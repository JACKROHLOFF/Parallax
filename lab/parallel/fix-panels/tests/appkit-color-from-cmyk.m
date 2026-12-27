// A color of inks can be turned into light: into every RGB and gray space, by name and by color space. No ink is white, full black is black, and each ink takes away its own light. How much exactly is a
// matter of the profile (macOS 27.3.1 gives 0 0.64 0.86 for full cyan), so only what holds for every profile is asked here.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
static void expect(BOOL ok, NSString *space, const char *what) { if (!ok) { fprintf(stderr, "FAIL: %s: %s\n", [space UTF8String], what); failures++; } }

int main(void) { @autoreleasepool {
    for (NSString *space in [NSArray arrayWithObjects: NSDeviceRGBColorSpace, NSCalibratedRGBColorSpace, nil]) {
        CGFloat r, g, b, a;
        NSColor *white = [[NSColor colorWithDeviceCyan: 0 magenta: 0 yellow: 0 black: 0 alpha: 0.5] colorUsingColorSpaceName: space], *black = [[NSColor colorWithDeviceCyan: 1 magenta: 1 yellow: 1 black: 1 alpha: 1] colorUsingColorSpaceName: space],
                *cyan = [[NSColor colorWithDeviceCyan: 1 magenta: 0 yellow: 0 black: 0 alpha: 1] colorUsingColorSpaceName: space];

        expect(white != nil && black != nil && cyan != nil, space, "there is such a color");
        if (white == nil || black == nil || cyan == nil) continue;
        [white getRed: &r green: &g blue: &b alpha: &a]; expect(r > .99 && g > .99 && b > .99 && a == 0.5, space, "no ink is white, and what it lets through stays");
        [black getRed: &r green: &g blue: &b alpha: &a]; expect(r < .01 && g < .01 && b < .01, space, "all inks are black");
        [cyan getRed: &r green: &g blue: &b alpha: &a]; expect(r < .01 && g > .6 && b > .8, space, "cyan takes the red");
    }
    for (NSString *space in [NSArray arrayWithObjects: NSDeviceWhiteColorSpace, NSCalibratedWhiteColorSpace, nil]) {
        NSColor *white = [[NSColor colorWithDeviceCyan: 0 magenta: 0 yellow: 0 black: 0 alpha: 1] colorUsingColorSpaceName: space], *black = [[NSColor colorWithDeviceCyan: 0 magenta: 0 yellow: 0 black: 1 alpha: 1] colorUsingColorSpaceName: space];

        expect(white != nil && [white whiteComponent] > .99, space, "no ink is white");
        expect(black != nil && [black whiteComponent] < .2, space, "black ink is dark");
    }
    expect([[NSColor colorWithDeviceCyan: 0 magenta: 1 yellow: 1 black: 0 alpha: 1] colorUsingColorSpace: [NSColorSpace sRGBColorSpace]] != nil, @"sRGB", "there is such a color");
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures != 0;
} }

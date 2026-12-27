// What controls look like: the colour of flat places (a point and its eight neighbours have one colour) in a picture of every
// control in every state, light and dark, without a window and without text. One line per place: name, x, y, red, green, blue, alpha.
// EVERY=1 says the colour of every place of the grid, flat or not: that is what an implementation is held against
// (factory/look_judge.py). The accent colour is asked first: it is the user's.
#import <Cocoa/Cocoa.h>
#include <stdio.h>
#include <stdlib.h>

static BOOL every;

static void look(const char *name, NSView *view) {
    NSRect bounds = [view bounds];
    int wide = (int) ceil(NSWidth(bounds)), high = (int) ceil(NSHeight(bounds));
    NSBitmapImageRep *rep = [[[NSBitmapImageRep alloc] initWithBitmapDataPlanes: NULL pixelsWide: wide * 2 pixelsHigh: high * 2 bitsPerSample: 8
                                samplesPerPixel: 4 hasAlpha: YES isPlanar: NO colorSpaceName: NSDeviceRGBColorSpace bytesPerRow: 0 bitsPerPixel: 0] autorelease];

    [rep setSize: NSMakeSize(wide, high)];
    [view cacheDisplayInRect: bounds toBitmapImageRep: rep];
    unsigned char *data = [rep bitmapData];
    NSInteger row = [rep bytesPerRow];

    for (int y = 3; y < high * 2 - 1; y += high * 2 > 24 ? 6 : 4)
        for (int x = 3; x < wide * 2 - 1; x += wide * 2 > 80 ? 14 : 6) {
            unsigned char *here = data + y * row + x * 4;
            int most = 0;

            for (int j = -1; j <= 1; j++)
                for (int i = -1; i <= 1; i++)
                    for (int k = 0; k < 4; k++)
                        most = MAX(most, abs(here[k] - here[j * row + i * 4 + k]));
            if (every || most <= 2)
                printf("%s %d %d %d %d %d %d\n", name, x, y, here[0], here[1], here[2], here[3]);
        }
}

int main(int argc, char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        setvbuf(stdout, NULL, _IOLBF, 0);
        every = getenv("EVERY") != NULL;
        for (int dark = 0; dark < 2; dark++) {
            NSAppearance *appearance = [NSAppearance appearanceNamed: dark ? NSAppearanceNameDarkAqua : NSAppearanceNameAqua];
            const char *tone = dark ? "dark" : "light";
            char name[200];

            [NSApp setAppearance: appearance];
            for (int size = 0; size <= 3; size++) {
                static const int styles[] = {1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
                static const char *const states[] = {"plain", "on", "pressed", "off", "off-on"};

                for (int k = 0; k < 13 + 2; k++)
                    for (int s = 0; s < 5; s++) {
                        if (size == 3 && k < 13 && styles[k] == 15)
                            continue;
                        NSButton *b = [[[NSButton alloc] initWithFrame: NSMakeRect(0, 0, 60, 32)] autorelease];
                        if (k < 13) {
                            [b setButtonType: NSButtonTypePushOnPushOff];
                            [b setBezelStyle: styles[k]];
                        } else
                            [b setButtonType: k == 13 ? NSButtonTypeSwitch : NSButtonTypeRadio];
                        [b setTitle: @""];
                        [b setControlSize: size];
                        [b setState: s == 1 || s == 4];
                        [b setEnabled: s < 3];
                        [[b cell] setHighlighted: s == 2];
                        [b setAppearance: appearance];
                        snprintf(name, sizeof name, "%s/%s-%d/size%d/%s", tone, k < 13 ? "bezel" : k == 13 ? "check" : "radio", k < 13 ? styles[k] : 0, size, states[s]);
                        look(name, b);
                    }
                for (int s = 0; s < 2; s++) {
                    NSRect frame = NSMakeRect(0, 0, 100, 30);
                    NSMutableArray *views = [NSMutableArray array];
                    NSSwitch *sw = [[[NSSwitch alloc] initWithFrame: NSMakeRect(0, 0, 70, 30)] autorelease], *on = [[[NSSwitch alloc] initWithFrame: NSMakeRect(0, 0, 70, 30)] autorelease];
                    NSSlider *slider = [[[NSSlider alloc] initWithFrame: frame] autorelease], *dial = [[[NSSlider alloc] initWithFrame: frame] autorelease];
                    NSStepper *stepper = [[[NSStepper alloc] initWithFrame: NSMakeRect(0, 0, 40, 40)] autorelease];
                    NSPopUpButton *up = [[[NSPopUpButton alloc] initWithFrame: frame pullsDown: NO] autorelease], *down = [[[NSPopUpButton alloc] initWithFrame: frame pullsDown: YES] autorelease];
                    NSTextField *field = [[[NSTextField alloc] initWithFrame: frame] autorelease];
                    NSComboBox *combo = [[[NSComboBox alloc] initWithFrame: frame] autorelease];
                    NSColorWell *well = [[[NSColorWell alloc] initWithFrame: frame] autorelease];
                    NSSegmentedControl *one = [NSSegmentedControl segmentedControlWithLabels: @[ @"", @"", @"" ] trackingMode: NSSegmentSwitchTrackingSelectOne target: nil action: NULL];
                    NSSegmentedControl *any = [NSSegmentedControl segmentedControlWithLabels: @[ @"", @"", @"" ] trackingMode: NSSegmentSwitchTrackingSelectAny target: nil action: NULL];
                    static const char *const names[] = {"switch", "switch-on", "slider", "dial", "stepper", "pop-up", "pull-down", "field", "combo", "well", "segments-one", "segments-any"};

                    [on setState: 1];
                    [slider setDoubleValue: 0.5];
                    [dial setSliderType: NSSliderTypeCircular];
                    [well setColor: [NSColor redColor]];
                    for (NSSegmentedControl *c in @[ one, any ]) {
                        for (int i = 0; i < 3; i++)
                            [c setWidth: 30 forSegment: i];
                        [c setSelectedSegment: 1];
                        [c setFrame: frame];
                    }
                    [views addObjectsFromArray: @[ sw, on, slider, dial, stepper, up, down, field, combo, well, one, any ]];
                    for (NSUInteger i = 0; i < [views count]; i++) {
                        NSControl *c = [views objectAtIndex: i];

                        [c setControlSize: size];
                        [c setEnabled: !s];
                        [c setAppearance: appearance];
                        snprintf(name, sizeof name, "%s/%s/size%d/%s", tone, names[i], size, s ? "off" : "plain");
                        look(name, c);
                    }
                }
            }
            NSProgressIndicator *bar = [[[NSProgressIndicator alloc] initWithFrame: NSMakeRect(0, 0, 100, 20)] autorelease];
            [bar setIndeterminate: NO];
            [bar setDoubleValue: 50];
            [bar setAppearance: appearance];
            snprintf(name, sizeof name, "%s/progress", tone);
            look(name, bar);
            NSLevelIndicator *level = [[[NSLevelIndicator alloc] initWithFrame: NSMakeRect(0, 0, 100, 18)] autorelease];
            [level setLevelIndicatorStyle: NSLevelIndicatorStyleContinuousCapacity];
            [level setMaxValue: 10];
            [level setDoubleValue: 4];
            [level setAppearance: appearance];
            snprintf(name, sizeof name, "%s/level", tone);
            look(name, level);
            NSBox *box = [[[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 100, 60)] autorelease];
            [box setTitlePosition: NSNoTitle];
            [box setAppearance: appearance];
            snprintf(name, sizeof name, "%s/box", tone);
            look(name, box);
        }
        printf("done\n");
    }
    return 0;
}

// clang -framework AppKit control-metrics.m -o control-metrics && ./control-metrics > control-metrics.macos
// What AppKit adds around the text or picture of a control, for every kind and size: the size without the text's own, the alignment insets, the baseline. Taken apart like this it
// doesn't depend on the font, and a system with other fonts can use the same numbers. control-sizes.m asks for the finished sizes. No window is shown.
#import <AppKit/AppKit.h>
#include <stdio.h>

static double textWidth(NSString *text, NSFont *font) { return [text length] ? [text sizeWithAttributes: @{NSFontAttributeName: font}].width : 0; }

static void say(const char *name, const char *size, const char *what, NSView *view, double text) {
    @try {
        NSSize own = [view intrinsicContentSize];
        NSEdgeInsets i = [view alignmentRectInsets];
        printf("%s | %s | %s: ", name, size, what);
        if (own.width < 0) printf("no width"); else printf("text+%g", round((own.width - text) * 100) / 100);
        printf(" x %g, insets %g %g %g %g, baseline %g, first %g", own.height, i.top, i.left, i.bottom, i.right, [view baselineOffsetFromBottom], [view firstBaselineOffsetFromTop]);
        if ([view isKindOfClass: [NSControl class]] && [(NSControl *) view cell]) {
            NSSize cell = [[(NSControl *) view cell] cellSize];
            if (cell.width < 9999) printf(", cell text+%g x %g", round((cell.width - text) * 100) / 100, cell.height); else printf(", cell - x %g", cell.height);
        }
        if ([view respondsToSelector: @selector(sizeToFit)]) { [(NSControl *) view sizeToFit]; printf(", fits text+%g x %g", round(([view frame].size.width - text) * 100) / 100, [view frame].size.height); }
        printf("\n");
    } @catch (NSException *e) { printf("%s\n", [[e name] UTF8String]); }
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSControlSize sizes[] = {NSControlSizeMini, NSControlSizeSmall, NSControlSizeRegular, NSControlSizeLarge, 4};
        const char *names[] = {"mini", "small", "regular", "large", "extra large"};
        struct { const char *name; NSBezelStyle style; } bezels[] = {{"automatic", 0}, {"push", 1}, {"flexible push", 2}, {"disclosure", 5}, {"shadowless square", 6}, {"circular", 7}, {"textured square", 8}, {"help", 9},
            {"small square", 10}, {"toolbar", 11}, {"accessory bar action", 12}, {"accessory bar", 13}, {"push disclosure", 14}, {"badge", 15}, {"glass", 16}};
        NSString *texts[] = {@"", @"i", @"Button", @"A much longer title", @"Two\nlines"};
        NSRect frame = NSMakeRect(0, 0, 100, 40);
        for (int s = 0; s < 5; s++) {
            NSFont *font = [NSFont systemFontOfSize: [NSFont systemFontSizeForControlSize: sizes[s]]], *big = [NSFont systemFontOfSize: 20];
            printf("font of %s: %g\n", names[s], [font pointSize]);
#define SET(view) [(NSControl *) view setControlSize: sizes[s]]; [(NSControl *) view setFont: font]
            for (int b = 0; b < 15; b++) {
                for (int t = 0; t < 5; t++) {
                    NSButton *one = [[NSButton alloc] initWithFrame: frame]; [one setBezelStyle: bezels[b].style]; SET(one); [one setTitle: texts[t]];
                    double w = t == 4 ? fmax(textWidth(@"Two", font), textWidth(@"lines", font)) : textWidth(texts[t], font);
                    say(bezels[b].name, names[s], t == 0 ? "no title" : t == 1 ? "i" : t == 2 ? "Button" : t == 3 ? "long" : "two lines", one, w);
                }
                NSButton *one = [[NSButton alloc] initWithFrame: frame]; [one setBezelStyle: bezels[b].style]; SET(one); [one setTitle: @"Button"]; [one setFont: big]; say(bezels[b].name, names[s], "20 point font", one, textWidth(@"Button", big));
                [one setFont: font]; [one setBordered: NO]; say(bezels[b].name, names[s], "without border", one, textWidth(@"Button", font));
                for (int side = 16; side <= 40; side += 24) for (int p = 1; p < 6; p++) {
                    if (p == 4) continue;
                    NSImage *image = [[NSImage alloc] initWithSize: NSMakeSize(side, side)]; [image lockFocus]; NSRectFill(NSMakeRect(0, 0, side, side)); [image unlockFocus];
                    one = [[NSButton alloc] initWithFrame: frame]; [one setBezelStyle: bezels[b].style]; SET(one); [one setTitle: p == 1 ? @"" : @"Button"]; [one setImage: image]; [one setImagePosition: p];
                    char what[60]; snprintf(what, 60, "picture %d position %d", side, p); say(bezels[b].name, names[s], what, one, p == 1 ? side : p == 2 || p == 3 ? side + textWidth(@"Button", font) : fmax(side, textWidth(@"Button", font)));
                }
            }
            for (int k = 0; k < 12; k++) for (int t = 0; t < 4; t++) {
                NSString *x = texts[t]; NSView *v = nil; const char *kind = "";
                switch (k) {
                case 0: v = [NSButton checkboxWithTitle: x target: nil action: NULL]; kind = "checkbox"; break;
                case 1: v = [NSButton radioButtonWithTitle: x target: nil action: NULL]; kind = "radio button"; break;
                case 2: v = [NSTextField labelWithString: x]; kind = "label"; break;
                case 3: v = [NSTextField textFieldWithString: x]; kind = "text field"; break;
                case 4: v = [[NSSearchField alloc] initWithFrame: frame]; [(NSControl *) v setStringValue: x]; kind = "search field"; break;
                case 5: case 6: v = [[NSPopUpButton alloc] initWithFrame: frame pullsDown: k == 6]; if (t || k == 6) [(NSPopUpButton *) v addItemWithTitle: x]; kind = k == 5 ? "pop-up" : "pull-down"; break;
                case 7: v = [[NSComboBox alloc] initWithFrame: frame]; [(NSControl *) v setStringValue: x]; kind = "combo box"; break;
                case 8: v = [NSSegmentedControl segmentedControlWithLabels: @[x] trackingMode: 0 target: nil action: NULL]; kind = "segmented, one"; break;
                case 9: v = [NSSegmentedControl segmentedControlWithLabels: @[x, x, x] trackingMode: 0 target: nil action: NULL]; kind = "segmented, three"; break;
                case 10: v = [[NSTokenField alloc] initWithFrame: frame]; kind = "token field"; break;
                case 11: v = [[NSSecureTextField alloc] initWithFrame: frame]; [(NSControl *) v setStringValue: x]; kind = "secure field"; break;
                }
                SET(v);
                say(kind, names[s], t == 0 ? "no title" : t == 1 ? "i" : t == 2 ? "Button" : "long", v, textWidth(x, font) * (k == 9 ? 3 : k == 11 ? 0 : 1));
            }
            // pictures and bare pop-ups
            for (int b = 0; b < 13; b++) { NSPopUpButton *v = [[NSPopUpButton alloc] initWithFrame: frame pullsDown: NO]; [v addItemWithTitle: @"Button"]; [v setBezelStyle: bezels[b].style]; SET(v); char what[60]; snprintf(what, 60, "style %s", bezels[b].name); say("pop-up", names[s], what, v, textWidth(@"Button", font)); }
            { NSPopUpButton *v = [[NSPopUpButton alloc] initWithFrame: frame pullsDown: NO]; [v addItemWithTitle: @"Button"]; [v setBordered: NO]; SET(v); say("pop-up", names[s], "without border", v, textWidth(@"Button", font)); }
            for (int style = 0; style < 9; style++) { NSSegmentedControl *v = [NSSegmentedControl segmentedControlWithLabels: @[@"Button", @"Button"] trackingMode: 0 target: nil action: NULL]; [v setSegmentStyle: style]; SET(v); char what[60]; snprintf(what, 60, "style %d", style); say("segmented", names[s], what, v, 2 * textWidth(@"Button", font)); }
            for (int style = 0; style < 4; style++) { NSDatePicker *v = [[NSDatePicker alloc] initWithFrame: frame]; [v setDatePickerStyle: style]; SET(v); char what[60]; snprintf(what, 60, "style %d", style); say("date picker", names[s], what, v, 0); }
            for (int k = 0; k < 9; k++) {
                NSView *v = nil; const char *kind = "";
                switch (k) {
                case 0: v = [[NSSlider alloc] initWithFrame: frame]; kind = "slider"; break;
                case 1: v = [[NSSlider alloc] initWithFrame: NSMakeRect(0, 0, 20, 100)]; [(NSSlider *) v setVertical: YES]; kind = "upright slider"; break;
                case 2: v = [[NSSlider alloc] initWithFrame: frame]; [(NSSlider *) v setNumberOfTickMarks: 5]; kind = "slider with ticks"; break;
                case 3: v = [[NSSlider alloc] initWithFrame: frame]; [(NSSlider *) v setSliderType: NSSliderTypeCircular]; kind = "circular slider"; break;
                case 4: v = [[NSStepper alloc] initWithFrame: frame]; kind = "stepper"; break;
                case 5: v = [[NSSwitch alloc] initWithFrame: frame]; kind = "switch"; break;
                case 6: v = [[NSLevelIndicator alloc] initWithFrame: frame]; kind = "level indicator"; break;
                case 7: v = [[NSProgressIndicator alloc] initWithFrame: frame]; kind = "bar"; break;
                case 8: v = [[NSProgressIndicator alloc] initWithFrame: frame]; [(NSProgressIndicator *) v setStyle: NSProgressIndicatorStyleSpinning]; kind = "spinner"; break;
                }
                [(NSControl *) v setControlSize: sizes[s]]; say(kind, names[s], "-", v, 0);
            }
            { NSColorWell *v = [[NSColorWell alloc] initWithFrame: frame]; if ([v respondsToSelector: @selector(setControlSize:)]) [(NSControl *) v setControlSize: sizes[s]]; say("colour well", names[s], "-", v, 0); }
        }
    }
    return 0;
}

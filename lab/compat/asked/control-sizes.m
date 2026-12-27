// clang -framework AppKit control-sizes.m -o control-sizes && ./control-sizes > control-sizes.macos
// How large the controls of AppKit want to be, in every control size: the intrinsic size, the fitting size, the frame after -sizeToFit, the alignment insets, the baseline
// and the hugging priorities. Everything laid out by constraints, and every SwiftUI control, takes its place from these. No window is shown.
#import <AppKit/AppKit.h>
#include <stdio.h>

static void say(const char *name, const char *size, NSView *view) {
    @try {
        NSSize own = [view intrinsicContentSize], fitting = [view fittingSize];
        NSEdgeInsets insets = [view alignmentRectInsets];
        printf("%s %s: own %g x %g, fitting %g x %g, insets %g %g %g %g, baseline %g from the top %g, hugging %g %g, ", name, size, own.width, own.height, fitting.width, fitting.height,
               insets.top, insets.left, insets.bottom, insets.right, [view baselineOffsetFromBottom], [view firstBaselineOffsetFromTop],
               [view contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal], [view contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationVertical]);
        if ([view respondsToSelector: @selector(sizeToFit)]) {
            [(NSControl *) view sizeToFit];
            printf("after sizeToFit %g x %g\n", [view frame].size.width, [view frame].size.height);
        } else {
            printf("no sizeToFit\n");
        }
    } @catch (NSException *e) {
        printf("%s\n", [[e name] UTF8String]);
    }
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSControlSize sizes[] = {NSControlSizeMini, NSControlSizeSmall, NSControlSizeRegular, NSControlSizeLarge};
        const char *names[] = {"mini", "small", "regular", "large"};
        for (int i = 0; i < 4; i++) {
            NSRect frame = NSMakeRect(0, 0, 100, 40);
            NSFont *font = [NSFont systemFontOfSize: [NSFont systemFontSizeForControlSize: sizes[i]]];
            struct { const char *name; NSView *view; } all[40];
            int n = 0;
#define ADD(what, ...) all[n].name = what, all[n++].view = __VA_ARGS__
            struct { const char *name; NSBezelStyle style; } bezels[] = {{"button push", NSBezelStyleRounded}, {"button flexible push", NSBezelStyleRegularSquare}, {"button toolbar", NSBezelStyleTexturedRounded},
                {"button help", NSBezelStyleHelpButton}, {"button circular", NSBezelStyleCircular}, {"button inline", NSBezelStyleInline}, {"button accessory bar", NSBezelStyleRecessed},
                {"button accessory bar action", NSBezelStyleRoundRect}, {"button small square", NSBezelStyleSmallSquare}, {"button disclosure", NSBezelStyleDisclosure},
                {"button push disclosure", NSBezelStyleRoundedDisclosure}};
            for (int b = 0; b < 11; b++) {
                NSButton *button = [[NSButton alloc] initWithFrame: frame];
                [button setBezelStyle: bezels[b].style];
                [button setTitle: b == 3 || b == 9 || b == 10 ? @"" : @"Button"];
                ADD(bezels[b].name, button);
            }
            ADD("checkbox", [NSButton checkboxWithTitle: @"Check" target: nil action: NULL]);
            ADD("radio button", [NSButton radioButtonWithTitle: @"Radio" target: nil action: NULL]);
            ADD("label", [NSTextField labelWithString: @"Label"]);
            ADD("wrapping label", [NSTextField wrappingLabelWithString: @"Label"]);
            ADD("text field", [NSTextField textFieldWithString: @"Text"]);
            ADD("empty text field", [NSTextField textFieldWithString: @""]);
            ADD("secure field", [[NSSecureTextField alloc] initWithFrame: frame]);
            ADD("search field", [[NSSearchField alloc] initWithFrame: frame]);
            NSPopUpButton *popup = [[NSPopUpButton alloc] initWithFrame: frame pullsDown: NO];
            [popup addItemWithTitle: @"Item"];
            ADD("pop-up button", popup);
            NSComboBox *combo = [[NSComboBox alloc] initWithFrame: frame];
            [combo setStringValue: @"Item"];
            ADD("combo box", combo);
            ADD("segmented", [NSSegmentedControl segmentedControlWithLabels: @[@"One", @"Two"] trackingMode: NSSegmentSwitchTrackingSelectOne target: nil action: NULL]);
            ADD("slider", [[NSSlider alloc] initWithFrame: frame]);
            NSSlider *ticks = [[NSSlider alloc] initWithFrame: frame];
            [ticks setNumberOfTickMarks: 5];
            ADD("slider with ticks", ticks);
            NSSlider *circular = [[NSSlider alloc] initWithFrame: frame];
            [circular setSliderType: NSSliderTypeCircular];
            ADD("circular slider", circular);
            ADD("stepper", [[NSStepper alloc] initWithFrame: frame]);
            ADD("switch", [[NSSwitch alloc] initWithFrame: frame]);
            ADD("bar", [[NSProgressIndicator alloc] initWithFrame: frame]);
            NSProgressIndicator *spinner = [[NSProgressIndicator alloc] initWithFrame: frame];
            [spinner setStyle: NSProgressIndicatorStyleSpinning];
            ADD("spinner", spinner);
            ADD("level indicator", [[NSLevelIndicator alloc] initWithFrame: frame]);
            ADD("date picker", [[NSDatePicker alloc] initWithFrame: frame]);
            ADD("colour well", [[NSColorWell alloc] initWithFrame: frame]);
            ADD("token field", [[NSTokenField alloc] initWithFrame: frame]);
            for (int v = 0; v < n; v++) {
                if ([all[v].view respondsToSelector: @selector(setControlSize:)])
                    [(NSControl *) all[v].view setControlSize: sizes[i]];
                if ([all[v].view respondsToSelector: @selector(setFont:)])
                    [(NSControl *) all[v].view setFont: font];
                say(all[v].name, names[i], all[v].view);
            }
        }
        NSBox *line = [[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 100, 5)];
        [line setBoxType: NSBoxSeparator];
        say("separator", "-", line);
        NSBox *box = [[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 100, 50)];
        say("box", "-", box);
        printf("scroller width %g, small %g\n", [NSScroller scrollerWidthForControlSize: NSControlSizeRegular scrollerStyle: NSScrollerStyleLegacy],
               [NSScroller scrollerWidthForControlSize: NSControlSizeSmall scrollerStyle: NSScrollerStyleLegacy]);
    }
    return 0;
}

// clang -framework AppKit appkit-box-separator-size.m -o t && ./t
// What a separator, a titled box, sliders, wheels and level indicators ask of a layout, and that the room which is left over goes to the list and not to the line above it.
// The numbers are macOS 27.3's (compat/asked/control-sizes.m, with the SDKs of macOS 15 and 27).
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
#define CHECK(what, ...) do { if (!(what)) { failures++; printf("FAIL line %d: %s ", __LINE__, #what); printf("" __VA_ARGS__); putchar('\n'); } } while (0)

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSBox *line = [[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 100, 5)];
    [line setBoxType: NSBoxSeparator];
    CHECK(NSEqualSizes([line intrinsicContentSize], NSMakeSize(NSViewNoIntrinsicMetric, 1)), "%s", [NSStringFromSize([line intrinsicContentSize]) UTF8String]);
    CHECK([line alignmentRectInsets].top == 2 && [line alignmentRectInsets].bottom == 2 && [line alignmentRectInsets].left == 0);
    CHECK([line contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationVertical] == 750);
    CHECK([line contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 250);
    CHECK([line fittingSize].height == 5);
    NSBox *upright = [[NSBox alloc] initWithFrame: NSMakeRect(0, 0, 5, 100)];
    [upright setBoxType: NSBoxSeparator];
    CHECK([upright intrinsicContentSize].width == 1 && [upright intrinsicContentSize].height == NSViewNoIntrinsicMetric);

    // a line above a list, in a window: the line stays a line
    NSView *content = [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 300, 200)], *list = [[NSView alloc] initWithFrame: NSZeroRect];
    NSBox *between = [[NSBox alloc] initWithFrame: NSMakeRect(0, 100, 300, 5)];
    [between setBoxType: NSBoxSeparator];
    for (NSView *v in @[ between, list ]) { [v setTranslatesAutoresizingMaskIntoConstraints: NO]; [content addSubview: v]; }
    [NSLayoutConstraint activateConstraints: @[ [[content widthAnchor] constraintEqualToConstant: 300], [[content heightAnchor] constraintEqualToConstant: 200], [[between topAnchor] constraintEqualToAnchor: [content topAnchor]],
        [[list topAnchor] constraintEqualToAnchor: [between bottomAnchor]], [[list bottomAnchor] constraintEqualToAnchor: [content bottomAnchor]], [[between leadingAnchor] constraintEqualToAnchor: [content leadingAnchor]],
        [[between trailingAnchor] constraintEqualToAnchor: [content trailingAnchor]], [[list leadingAnchor] constraintEqualToAnchor: [content leadingAnchor]], [[list trailingAnchor] constraintEqualToAnchor: [content trailingAnchor]] ]];
    [content layoutSubtreeIfNeeded];
    CHECK(NSHeight([between frame]) == 5, "%g", NSHeight([between frame]));
    CHECK(NSHeight([list frame]) == 199, "%g", NSHeight([list frame]));

    NSSlider *slider = [[NSSlider alloc] initWithFrame: NSMakeRect(0, 0, 100, 40)];
    [slider sizeToFit];
    CHECK(NSWidth([slider frame]) == 100, "%g", NSWidth([slider frame]));
    [slider setSliderType: NSSliderTypeCircular];
    CHECK([slider contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 750);
    NSLevelIndicator *level = [[NSLevelIndicator alloc] initWithFrame: NSMakeRect(0, 0, 100, 40)];
    CHECK([level intrinsicContentSize].width == NSViewNoIntrinsicMetric && [level intrinsicContentSize].height == 16);
    [level sizeToFit];
    CHECK(NSEqualSizes([level frame].size, NSMakeSize(100, 18)));
    NSProgressIndicator *wheel = [[NSProgressIndicator alloc] initWithFrame: NSMakeRect(0, 0, 100, 40)];
    CHECK([wheel contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 250);
    [wheel setStyle: NSProgressIndicatorStyleSpinning];
    CHECK([wheel contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 750);
    CHECK([[[NSSwitch alloc] initWithFrame: NSMakeRect(0, 0, 100, 40)] contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 750);
    NSTextField *label = [NSTextField labelWithString: @"Label"];
    CHECK([label contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 251);
    CHECK([[NSTextField wrappingLabelWithString: @"Label"] contentHuggingPriorityForOrientation: NSLayoutConstraintOrientationHorizontal] == 250);
    CHECK(fmod([label intrinsicContentSize].width * 2, 1) == 0, "%g", [label intrinsicContentSize].width);
    CHECK(fmod([label fittingSize].width, 1) == 0 && [label fittingSize].width >= NSWidth([label frame]), "%g", [label fittingSize].width);
    printf(failures ? "%d FAILED\n" : "PASS\n", failures);
    return failures != 0;
} }

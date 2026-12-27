// clang -framework AppKit appkit-stack-view-even-spacing.m -o t && ./t
// Stack views share out the room that is left as their distribution says (NSStackView.h and its documentation): evenly between the views, evenly between their centers,
// or around a centered group; also when a view has its size from constraints and none of its own (the picture in MacPass' welcome window).
#import <AppKit/AppKit.h>
#include <math.h>
#include <stdio.h>

static int failures;
#define CHECK(what, ...) do { if (!(what)) { failures++; printf("FAIL line %d: %s ", __LINE__, #what); printf("" __VA_ARGS__); putchar('\n'); } } while (0)
#define NEAR(a, b) CHECK(fabs((a) - (b)) <= 0.5, "%g, not %g", (double) (a), (double) (b))

static NSView *box(CGFloat w, CGFloat h) {
    NSView *v = [[NSView alloc] initWithFrame: NSZeroRect];
    [v setTranslatesAutoresizingMaskIntoConstraints: NO];
    [[[v widthAnchor] constraintEqualToConstant: w] setActive: YES];
    [[[v heightAnchor] constraintEqualToConstant: h] setActive: YES];
    return v;
}
static NSStackView *stack(NSArray *views, NSStackViewDistribution d, CGFloat width) {
    NSStackView *s = [NSStackView stackViewWithViews: views];
    NSView *in = [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 500, 100)];
    [s setTranslatesAutoresizingMaskIntoConstraints: NO];
    [s setDistribution: d]; [s setSpacing: 10];
    [in addSubview: s];
    if (width > 0) [[[s widthAnchor] constraintEqualToConstant: width] setActive: YES];
    [[[s leadingAnchor] constraintEqualToAnchor: [in leadingAnchor]] setActive: YES]; [[[s topAnchor] constraintEqualToAnchor: [in topAnchor]] setActive: YES];
    [in layoutSubtreeIfNeeded];
    return s;
}
#define X(v) NSMinX([(v) frame])
#define R(v) NSMaxX([(v) frame])

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSView *a = box(20, 20), *b = box(40, 20), *c = box(60, 20);
    stack(@[ a, b, c ], NSStackViewDistributionEqualSpacing, 300); // 300 - 120 = 180: 90 in each gap
    NEAR(X(a), 0); NEAR(X(b), 110); NEAR(X(c), 240); NEAR(NSWidth([b frame]), 40);

    a = box(20, 20), b = box(40, 20), c = box(60, 20);
    stack(@[ a, b, c ], NSStackViewDistributionEqualCentering, 300); // the centers of the first and the last at 10 and 270, the middle one at 140
    NEAR(NSMidX([a frame]), 10); NEAR(NSMidX([b frame]), 140); NEAR(NSMidX([c frame]), 270);

    a = box(20, 20), b = box(40, 20), c = box(60, 20);
    NSStackView *tight = stack(@[ a, b, c ], NSStackViewDistributionEqualSpacing, 0); // as small as it can be
    NEAR(NSWidth([tight frame]), 140); NEAR(X(b), 30);

    // the centered group, with sizes from constraints
    a = box(20, 20), b = box(40, 20);
    NSStackView *s = [[NSStackView alloc] initWithFrame: NSZeroRect];
    NSView *in = [[NSView alloc] initWithFrame: NSMakeRect(0, 0, 500, 100)];
    [s setTranslatesAutoresizingMaskIntoConstraints: NO]; [s setSpacing: 10];
    [s setDistribution: NSStackViewDistributionGravityAreas];
    [s addView: a inGravity: NSStackViewGravityCenter]; [s addView: b inGravity: NSStackViewGravityCenter];
    [in addSubview: s];
    NSLayoutConstraint *width = [[s widthAnchor] constraintEqualToConstant: 300];
    [width setActive: YES]; [[[s leadingAnchor] constraintEqualToAnchor: [in leadingAnchor]] setActive: YES]; [[[s topAnchor] constraintEqualToAnchor: [in topAnchor]] setActive: YES];
    [in layoutSubtreeIfNeeded];
    NEAR(X(a), 115); NEAR(R(b), 185);
    [width setActive: NO]; [in layoutSubtreeIfNeeded];
    NEAR(NSWidth([s frame]), 70);

    // another distribution leaves nothing behind
    [s setDistribution: NSStackViewDistributionFill]; [in layoutSubtreeIfNeeded];
    NEAR(X(a), 0); NEAR(X(b), 30);
    printf(failures ? "%d FAILED\n" : "PASS\n", failures);
    return failures != 0;
} }

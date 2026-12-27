// The rectangle functions of Core Graphics and Foundation with ordinary, empty, negative, null and infinite rectangles.
#import <Cocoa/Cocoa.h>

static void say(CGRect r) { printf(" {%g %g %g %g}", r.origin.x, r.origin.y, r.size.width, r.size.height); }

int main(void) {
    CGRect all[] = { {{10, 20}, {30, 40}}, {{40, 60}, {-30, -40}}, {{0, 0}, {0, 0}}, {{12, 25}, {0, 5}}, {{12, 25}, {5, 0}}, {{0.5, 0.5}, {0, 0}}, {{0.5, -0.5}, {1, 0.25}}, {{40, 20}, {5, 5}}, {{1.5, 1.5}, {-1, -1}}, CGRectNull, CGRectInfinite };
    int n = sizeof all / sizeof *all;
    for (int i = 0; i < n; i++) {
        CGRect a = all[i];
        printf("one %d", i); say(a); say(CGRectStandardize(a)); say(CGRectIntegral(a)); say(CGRectInset(a, 5, 10)); say(CGRectInset(a, 16, 0)); say(CGRectInset(a, -1, -2)); say(CGRectOffset(a, 1, 2)); say(NSIntegralRect(a)); say(NSInsetRect(a, 16, 0));
        printf(" %d%d%d %g %g %g %g %g %g %g %g %d\n", CGRectIsEmpty(a), CGRectIsNull(a), CGRectIsInfinite(a), CGRectGetMinX(a), CGRectGetMidX(a), CGRectGetMaxX(a), CGRectGetWidth(a), CGRectGetMinY(a), CGRectGetMidY(a), CGRectGetMaxY(a), CGRectGetHeight(a), NSIsEmptyRect(a));
        for (int k = 0; k < n; k++) {
            CGRect b = all[k];
            printf("two %d %d", i, k); say(CGRectIntersection(a, b)); say(CGRectUnion(a, b)); say(NSIntersectionRect(a, b)); say(NSUnionRect(a, b));
            printf(" %d%d%d %d%d%d\n", CGRectIntersectsRect(a, b), CGRectContainsRect(a, b), CGRectEqualToRect(a, b), NSIntersectsRect(a, b), NSContainsRect(a, b), NSEqualRects(a, b));
        }
    }
    return 0;
}

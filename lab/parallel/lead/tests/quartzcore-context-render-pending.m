// Standalone regression: -[CALayerContext renderPendingPresents] tells its renderer with -_setCompositesOnly: to draw what is there without
// laying out or displaying again. The method was lost when two repairs were joined, and applications ended with "unrecognized selector" (Halloy).
#import <QuartzCore/QuartzCore.h>
#include <stdio.h>

@interface CARenderer (Darling)
- (void) _setCompositesOnly: (BOOL) value;
@end

int main(void) {
    BOOL there = [CARenderer instancesRespondToSelector: @selector(_setCompositesOnly:)];
    printf(there ? "OK\n" : "FAIL: CARenderer has no -_setCompositesOnly:\n");
    return !there;
}

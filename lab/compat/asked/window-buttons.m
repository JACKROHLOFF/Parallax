// What size do a window's standard buttons ask for? An app that puts them into its own layout (Loop) uses it. Needs no app in front.
#import <AppKit/AppKit.h>
int main(void) { @autoreleasepool { [NSApplication sharedApplication];
 NSUInteger styles[] = {15, 15 | NSWindowStyleMaskFullSizeContentView, 15 | NSWindowStyleMaskUtilityWindow}; const char *names[] = {"ordinary", "full size content", "utility"};
 for (int s = 0; s < 3; s++) for (NSWindowButton b = 0; b < 3; b++) { NSButton *one = [NSWindow standardWindowButton:b forStyleMask:styles[s]]; NSSize i = one.intrinsicContentSize, f = one.fittingSize, c = one.cell.cellSize; NSEdgeInsets a = one.alignmentRectInsets;
  printf("%s %ld: %g x %g, intrinsic %g x %g, fitting %g x %g, cell %g x %g, insets %g %g %g %g, hugging %g %g, resists %g %g, translates %d, flipped %d\n", names[s], (long)b, one.frame.size.width, one.frame.size.height, i.width, i.height, f.width, f.height, c.width, c.height, a.top, a.left, a.bottom, a.right,
   [one contentHuggingPriorityForOrientation:0], [one contentHuggingPriorityForOrientation:1], [one contentCompressionResistancePriorityForOrientation:0], [one contentCompressionResistancePriorityForOrientation:1], one.translatesAutoresizingMaskIntoConstraints, one.isFlipped);
  [one sizeToFit]; printf("  after sizeToFit %g x %g\n", one.frame.size.width, one.frame.size.height); }
 NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 300, 200) styleMask:15 backing:2 defer:NO]; for (NSWindowButton b = 0; b < 3; b++) { NSButton *one = [w standardWindowButton:b]; printf("in a window %ld: %s, intrinsic %g x %g\n", (long)b, NSStringFromRect(one.frame).UTF8String, one.intrinsicContentSize.width, one.intrinsicContentSize.height); }
} return 0; }

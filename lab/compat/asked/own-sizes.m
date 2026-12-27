// clang -framework AppKit own-sizes.m -o own-sizes && ./own-sizes > own-sizes.macos
// Every public view class of AppKit, fresh and 100 x 40 points: the size it claims for itself, and how firmly. A container that inherits the rule of a small control collapses the window around it (NSBrowser in Bluetility).
#import <AppKit/AppKit.h>
#import <objc/runtime.h>

int main(void) { @autoreleasepool { [NSApplication sharedApplication]; unsigned n; Class *all = objc_copyClassList(&n);
  for (unsigned i = 0; i < n; i++) { Class c = all[i], up = c; while (up && up != [NSView class]) up = class_getSuperclass(up); const char *s = class_getName(c); if (!up || strncmp(s, "NS", 2) || strchr(s + 1, '.')) continue;
    @autoreleasepool { @try { NSView *v = [[c alloc] initWithFrame:NSMakeRect(0, 0, 100, 40)]; NSSize o = [v intrinsicContentSize]; NSEdgeInsets e = [v alignmentRectInsets];
      printf("%s: own %g x %g, insets %g %g %g %g, hugging %g %g, resisting %g %g\n", s, o.width, o.height, e.top, e.left, e.bottom, e.right, [v contentHuggingPriorityForOrientation:0], [v contentHuggingPriorityForOrientation:1], [v contentCompressionResistancePriorityForOrientation:0], [v contentCompressionResistancePriorityForOrientation:1]); } @catch (NSException *x) { printf("%s: %s\n", s, [[x name] UTF8String]); } } fflush(stdout); } return 0; } }

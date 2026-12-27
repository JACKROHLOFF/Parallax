// What the view of a view controller is that has no nib and makes none itself. Build: clang -framework Cocoa view-controller-without-a-nib.m
#import <Cocoa/Cocoa.h>
@interface Own : NSViewController @end
@implementation Own @end
@interface Named : NSViewController @end
@implementation Named - (void)loadView { [super loadView]; } @end
static void t(const char *w, NSViewController *c) { @try { NSView *v = [c view]; printf("%s: %s %s loaded %d nib %s mask %lx tamic %d\n", w, [NSStringFromClass([v class]) UTF8String], [NSStringFromRect([v frame]) UTF8String], [c isViewLoaded], [[c nibName] UTF8String], (unsigned long)[v autoresizingMask], [v translatesAutoresizingMaskIntoConstraints]); } @catch (NSException *e) { printf("%s: %s: %s\n", w, [[e name] UTF8String], [[e reason] UTF8String]); } }
int main(void) { setvbuf(stdout, NULL, _IOLBF, 0); [NSApplication sharedApplication];
 t("base init", [[NSViewController alloc] init]); t("base nil nil", [[NSViewController alloc] initWithNibName:nil bundle:nil]); t("own init", [[Own alloc] init]); t("own super", [[Named alloc] init]); t("base name", [[NSViewController alloc] initWithNibName:@"Nothing" bundle:nil]);
 t("split", [[NSSplitViewController alloc] init]); t("tab", [[NSTabViewController alloc] init]); return 0; }

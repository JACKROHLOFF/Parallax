#import <AppKit/AppKit.h>
@interface Y : NSView @end
@implementation Y - (BOOL)acceptsFirstResponder { return YES; } @end
@interface R : Y @end
@implementation R - (BOOL)becomeFirstResponder { return NO; } @end
int main() { @autoreleasepool { [NSApplication sharedApplication]; NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 400, 300) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:YES]; NSView *c = w.contentView; NSView *a = [NSView new], *y = [Y new], *r = [R new]; NSTextField *l = [NSTextField labelWithString:@"x"], *f = [NSTextField textFieldWithString:@"f"]; NSImageView *i = [NSImageView new]; NSButton *b = [NSButton buttonWithTitle:@"b" target:nil action:nil]; b.enabled = NO; NSTableView *t = [NSTableView new]; for (NSView *v in @[a, y, r, l, f, i, b, t]) [c addSubview:v]; NSTextField *out = [NSTextField textFieldWithString:@"o"]; NSView *oy = [Y new];
#define Q(x) ({ [w makeFirstResponder:y]; BOOL k = [w makeFirstResponder:x]; printf("%-6s %d -> %s\n", #x, k, w.firstResponder == w ? "window" : w.firstResponder == x ? "it" : w.firstResponder == y ? "y" : NSStringFromClass([w.firstResponder class]).UTF8String); })
Q(a); Q(y); Q(r); Q(l); Q(f); Q(i); Q(b); Q(t); Q(out); Q(oy); fflush(stdout); _exit(0); } }

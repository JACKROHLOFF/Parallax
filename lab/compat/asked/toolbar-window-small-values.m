// Darling's tests about these values and macOS 27.3.1 didn't agree: what a window without a file is called, when a toolbar is visible, how often an animation without a frame rate moves, the first values of a search item and of a drawn picture.
#import <Cocoa/Cocoa.h>
int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 300, 200) styleMask:15 backing:NSBackingStoreBuffered defer:YES];
#define SAY(x) printf("%s: %s\n", #x, [[NSString stringWithFormat:@"%@", (x)] UTF8String])
    SAY(w.representedFilename); w.representedURL = [NSURL URLWithString:@"https://example.org/a"]; SAY(w.representedFilename); SAY(w.representedURL);
    w.representedFilename = @"/tmp/x"; SAY(w.representedURL); w.representedURL = nil; SAY(w.representedFilename); SAY(w.representedURL); w.representedFilename = @""; SAY(w.representedURL);
    NSToolbar *t = [[NSToolbar alloc] initWithIdentifier:@"t"]; printf("toolbar alone visible %d\n", t.isVisible); w.toolbar = t; printf("in a window %d\n", t.isVisible); w.toolbar = nil; printf("taken out %d\n", t.isVisible);
    t.visible = YES; printf("alone, told to be visible %d\n", t.isVisible); w.toolbar = t; t.visible = NO; printf("in a window, hidden %d\n", t.isVisible); w.toolbar = nil; w.toolbar = t; printf("out and in again %d\n", t.isVisible);
    NSToolbar *u = [[NSToolbar alloc] initWithIdentifier:@"u"]; u.visible = NO; w.toolbar = u; printf("hidden before it came into a window %d\n", u.isVisible);
    NSAnimation *a = [[NSAnimation alloc] initWithDuration:0.3 animationCurve:NSAnimationLinear]; printf("frame rate %g\n", a.frameRate); a.animationBlockingMode = NSAnimationBlocking;
    __block int n = 0; NSDate *b = [NSDate date]; [a startAnimation]; printf("0.3 seconds took %.1f\n", -[b timeIntervalSinceNow]);
    NSSearchToolbarItem *s = [[NSSearchToolbarItem alloc] initWithItemIdentifier:@"s"]; printf("search item %g label %s\n", s.preferredWidthForSearchField, s.label.UTF8String);
    NSStatusItem *i = [NSStatusBar.systemStatusBar statusItemWithLength:-1]; printf("status item visible %d\n", i.isVisible);
    NSCustomImageRep *r = [[NSCustomImageRep alloc] initWithDrawSelector:@selector(description) delegate:w]; SAY(r.colorSpaceName);
    NSData *d = [NSKeyedArchiver archivedDataWithRootObject:s]; NSSearchToolbarItem *s2 = [NSKeyedUnarchiver unarchiveObjectWithData:d]; printf("archived: %s\n", s2.label.UTF8String);
} return 0; }

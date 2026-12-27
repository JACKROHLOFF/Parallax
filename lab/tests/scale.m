// scale: what the screen and a window say about Retina scaling
#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#include <stdio.h>
#include <unistd.h>
int main(void) { @autoreleasepool {
  [NSApplication sharedApplication]; [NSApp setActivationPolicy: 0];
  NSScreen *s = [NSScreen mainScreen]; NSRect f = [s frame], b = [s convertRectToBacking: f];
  printf("screen %gx%g scale %g backing %gx%g\n", f.size.width, f.size.height, [s backingScaleFactor], b.size.width, b.size.height);
  CGDirectDisplayID d = CGMainDisplayID(); CGDisplayModeRef m = CGDisplayCopyDisplayMode(d);
  printf("mode %zux%zu pixels %zux%zu\n", CGDisplayModeGetWidth(m), CGDisplayModeGetHeight(m), CGDisplayModeGetPixelWidth(m), CGDisplayModeGetPixelHeight(m));
  CFArrayRef a = CGDisplayCopyAllDisplayModes(d, NULL); printf("modes without options: %ld\n", a ? CFArrayGetCount(a) : -1);
  CGSize mm = CGDisplayScreenSize(d); printf("size %gx%g mm\n", mm.width, mm.height);
  NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 700, 440) styleMask: 15 backing: 2 defer: NO];
  printf("window before showing %g\n", [w backingScaleFactor]);
  NSRect v = [[w contentView] convertRectToBacking: [[w contentView] bounds]]; printf("view in pixels %gx%g\n", v.size.width, v.size.height);
  [w makeKeyAndOrderFront: nil];
  for (int i = 0; i < 20; i++) { NSEvent *e = [NSApp nextEventMatchingMask: NSUIntegerMax untilDate: [NSDate dateWithTimeIntervalSinceNow: 0.05] inMode: NSDefaultRunLoopMode dequeue: YES]; if (e) [NSApp sendEvent: e]; }
  v = [[w contentView] convertRectToBacking: [[w contentView] bounds]]; printf("shown %g, view in pixels %gx%g\n", [w backingScaleFactor], v.size.width, v.size.height); fflush(stdout); } return 0; }

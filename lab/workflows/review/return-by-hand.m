// return-by-hand.m: a dialog for a person's own keyboard: does Return press OK, and Escape Cancel, while the cursor stands in a text field? It makes no key events itself. Every line it prints is something that a person's key did.
//   clang -o return-by-hand return-by-hand.m -framework Cocoa && ./return-by-hand
#import <Cocoa/Cocoa.h>
@interface Hand : NSObject <NSApplicationDelegate> @end
@implementation Hand
- (void) ok: (id) x { printf("OK was pressed\n"); fflush(stdout); } - (void) cancel: (id) x { printf("Cancel was pressed\n"); fflush(stdout); } - (void) field: (id) x { printf("the field's own action ran\n"); fflush(stdout); }
- (BOOL) applicationShouldTerminateAfterLastWindowClosed: (NSApplication *) a { return YES; }
- (void) applicationDidFinishLaunching: (NSNotification *) n {
  NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(300, 400, 420, 170) styleMask: NSTitledWindowMask | NSClosableWindowMask backing: NSBackingStoreBuffered defer: NO]; [w setReleasedWhenClosed: NO]; [w setTitle: @"Return by hand"];
  NSString *names[] = { @"A, no action:", @"B, own action:" }; NSTextField *f[2];
  for (int i = 0; i < 2; i++) { NSTextField *l = [[NSTextField alloc] initWithFrame: NSMakeRect(20, 120 - 40 * i, 110, 22)]; [l setStringValue: names[i]]; [l setEditable: NO]; [l setBordered: NO]; [l setDrawsBackground: NO]; [[w contentView] addSubview: l];
    f[i] = [[NSTextField alloc] initWithFrame: NSMakeRect(140, 120 - 40 * i, 260, 22)]; [[w contentView] addSubview: f[i]]; }
  [f[1] setTarget: self]; [f[1] setAction: @selector(field:)]; [f[0] setNextKeyView: f[1]]; [f[1] setNextKeyView: f[0]];
  NSButton *ok = [[NSButton alloc] initWithFrame: NSMakeRect(310, 20, 90, 30)], *no = [[NSButton alloc] initWithFrame: NSMakeRect(210, 20, 90, 30)];
  [ok setTitle: @"OK"]; [ok setBezelStyle: NSRoundedBezelStyle]; [ok setKeyEquivalent: @"\r"]; [ok setTarget: self]; [ok setAction: @selector(ok:)]; [no setTitle: @"Cancel"]; [no setBezelStyle: NSRoundedBezelStyle]; [no setKeyEquivalent: @"\e"]; [no setTarget: self]; [no setAction: @selector(cancel:)];
  [[w contentView] addSubview: ok]; [[w contentView] addSubview: no]; [w setInitialFirstResponder: f[0]]; [w makeKeyAndOrderFront: nil]; [NSApp activateIgnoringOtherApps: YES]; [w makeFirstResponder: f[0]];
}
@end
int main(void) { @autoreleasepool { [NSApplication sharedApplication]; [NSApp setActivationPolicy: NSApplicationActivationPolicyRegular]; [NSApp setDelegate: [Hand new]]; [NSApp run]; } return 0; }

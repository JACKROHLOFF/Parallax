// settings-change-and-keep.m: a person changes settings in a window, quits, starts again and finds them. Two starts of the same program; the second one is asked what its window shows.
//   clang -o t settings-change-and-keep.m -framework Cocoa && ./t
#include "person.h"
#define DOMAIN @"com.example.fmf-settings"
@interface Form : NSObject { @public NSButton *check; NSPopUpButton *choice; NSSlider *slider; NSTextField *name; NSUserDefaultsController *c; } @end
@implementation Form
- (id) initIn: (NSView *) v {
  NSUserDefaults *u = [NSUserDefaults standardUserDefaults]; c = [[NSUserDefaultsController alloc] initWithDefaults: u initialValues: @{@"sound": @NO, @"theme": @0, @"size": @12.0, @"name": @"nobody"}]; [u registerDefaults: @{@"sound": @NO, @"theme": @0, @"size": @12.0, @"name": @"nobody"}];
  check = [[NSButton alloc] initWithFrame: NSMakeRect(20, 250, 200, 20)]; [check setButtonType: NSSwitchButton]; [check setTitle: @"Sound"]; choice = [[NSPopUpButton alloc] initWithFrame: NSMakeRect(20, 210, 200, 26) pullsDown: NO]; [choice addItemsWithTitles: @[@"Light", @"Dark", @"Auto"]];
  slider = [[NSSlider alloc] initWithFrame: NSMakeRect(20, 170, 200, 24)]; [slider setMinValue: 8]; [slider setMaxValue: 32]; name = [[NSTextField alloc] initWithFrame: NSMakeRect(20, 130, 200, 24)];
  for (NSView *s in @[check, choice, slider, name]) [v addSubview: s]; [check bind: @"value" toObject: c withKeyPath: @"values.sound" options: nil]; [choice bind: @"selectedIndex" toObject: c withKeyPath: @"values.theme" options: nil]; [slider bind: @"value" toObject: c withKeyPath: @"values.size" options: nil]; [name bind: @"value" toObject: c withKeyPath: @"values.name" options: nil]; return self;
}
- (NSString *) shows { return [NSString stringWithFormat: @"%d %@ %.0f %@", (int)[check state], [choice titleOfSelectedItem], [slider doubleValue], [name stringValue]]; }
@end
int main(int argc, char **argv) { @autoreleasepool {
  Desk *d = [Desk desk]; Form *f = [[Form alloc] initIn: [d->window contentView]]; [d rest];
  if (argc > 1) { printf("shows %s\n", [[f shows] UTF8String]); return 0; }
  is("at first", [f shows], @"0 Light 12 nobody");
  NSPoint p = NSMakePoint(30, 260); [d mouse: NSLeftMouseDown at: p clicks: 1 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 1 with: 0]; [d rest]; expect([f->check state] == 1, "a click on the box", "still off");
  [d mouse: NSLeftMouseDown at: NSMakePoint(100, 222) clicks: 1 with: 0]; for (int i = 0; i < 6; i++) [d mouse: NSLeftMouseDragged at: NSMakePoint(100, 222 - 4 * i) clicks: 1 with: 0]; [d mouse: NSLeftMouseUp at: NSMakePoint(100, 200) clicks: 1 with: 0]; [d rest]; // press, pull down, let go: one below the first
  NSString *chosen = [f->choice titleOfSelectedItem]; expect(![chosen isEqual: @"Light"], "another item is chosen with the mouse", "still Light"); int which = (int)[f->choice indexOfSelectedItem];
  p = [f->slider convertPoint: NSMakePoint(NSMaxX([f->slider bounds]) - 2, NSMidY([f->slider bounds])) toView: nil]; [d mouse: NSLeftMouseDown at: p clicks: 1 with: 0]; [d mouse: NSLeftMouseUp at: p clicks: 1 with: 0]; [d rest];
  [d->window makeFirstResponder: f->name]; [d type: @"Jo Å"]; [d key: 48 text: @"\t" with: 0]; is("the window shows it", [f shows], ([NSString stringWithFormat: @"1 %@ 32 Jo Å", chosen]));
  NSUserDefaults *u = [NSUserDefaults standardUserDefaults]; is("and it is in the settings", [NSString stringWithFormat: @"%@ %@ %.0f %@", [u objectForKey: @"sound"], [u objectForKey: @"theme"], [u doubleForKey: @"size"], [u objectForKey: @"name"]], ([NSString stringWithFormat: @"1 %d 32 Jo Å", which])); [u synchronize];
  NSTask *t = [NSTask new]; NSPipe *o = [NSPipe pipe]; [t setLaunchPath: [[NSBundle mainBundle] executablePath] ?: @(argv[0])]; [t setArguments: @[@"again"]]; [t setStandardOutput: o]; NSString *said = @"it didn't start"; @try { [t launch]; said = [[[NSString alloc] initWithData: [[o fileHandleForReading] readDataToEndOfFile] encoding: NSUTF8StringEncoding] autorelease]; } @catch (NSException *e) { said = [e reason]; }
  is("the next start shows it", [said stringByTrimmingCharactersInSet: [NSCharacterSet newlineCharacterSet]], ([NSString stringWithFormat: @"shows 1 %@ 32 Jo Å", chosen])); for (NSString *k in @[@"sound", @"theme", @"size", @"name"]) [u removeObjectForKey: k]; [u synchronize];
} return finish(); }

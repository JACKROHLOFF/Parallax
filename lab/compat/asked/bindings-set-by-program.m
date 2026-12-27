// A control bound to a model, then changed by the program and not by the person: does the model hear of it? And what if the model can't take it?
#import <AppKit/AppKit.h>
#include "survive.h"
@interface Model : NSObject { id _kept; int _sets; }
@property(retain) id value; @property int sets;
@end
@implementation Model
@synthesize sets = _sets;
- (id)value { return _kept; }
- (void)setValue:(id)v { _sets++; [_kept release]; _kept = [v retain]; }
- (id)onlyRead { return @"fixed"; }
@end
#define TRY(label, made, binding, first, change) do { if (ASK(label)) { @try { \
    Model *m = [[Model alloc] init]; [m setValue:first]; id c = made; [c bind:binding toObject:m withKeyPath:@"value" options:nil]; [m setSets:0]; \
    change; printf("%s: model %s after %d sets\n", label, [[[m value] description] UTF8String], [m sets]); \
    } @catch (NSException *e) { printf("%s raises %s\n", label, [[e name] UTF8String]); } } } while (0)
int main(int argc, char **argv) { SURVIVE(argc, argv, 10); @autoreleasepool { [NSApplication sharedApplication]; NSRect r = NSMakeRect(0, 0, 100, 24);
    TRY("text field stringValue", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", [c setStringValue:@"two"]);
    TRY("text field attributedStringValue", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", [c setAttributedStringValue:[[NSAttributedString alloc] initWithString:@"two"]]);
    TRY("text field objectValue", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", [c setObjectValue:@"two"]);
    TRY("text field intValue", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", [c setIntValue:2]);
    TRY("text field by key", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", [c setValue:@"two" forKey:@"stringValue"]);
    TRY("text field action", [[NSTextField alloc] initWithFrame:r], NSValueBinding, @"one", ([c setStringValue:@"two"], [c sendAction:NULL to:nil]));
    TRY("text field hidden", [[NSTextField alloc] initWithFrame:r], NSHiddenBinding, @NO, [c setHidden:YES]);
    TRY("text field enabled", [[NSTextField alloc] initWithFrame:r], NSEnabledBinding, @YES, [c setEnabled:NO]);
    TRY("text field color", [[NSTextField alloc] initWithFrame:r], NSTextColorBinding, [NSColor redColor], [c setTextColor:[NSColor blueColor]]);
    TRY("text field font", [[NSTextField alloc] initWithFrame:r], NSFontBinding, [NSFont systemFontOfSize:12], [c setFont:[NSFont systemFontOfSize:20]]);
    TRY("check box state", [NSButton checkboxWithTitle:@"x" target:nil action:NULL], NSValueBinding, @0, [c setState:1]);
    TRY("check box intValue", [NSButton checkboxWithTitle:@"x" target:nil action:NULL], NSValueBinding, @0, [c setIntValue:1]);
    TRY("check box click", [NSButton checkboxWithTitle:@"x" target:nil action:NULL], NSValueBinding, @0, [c performClick:nil]);
    TRY("button title", [NSButton buttonWithTitle:@"x" target:nil action:NULL], NSTitleBinding, @"one", [c setTitle:@"two"]);
    TRY("button image", [NSButton buttonWithTitle:@"x" target:nil action:NULL], NSImageBinding, nil, [c setImage:[NSImage imageNamed:NSImageNameFolder]]);
    TRY("switch state", [[NSSwitch alloc] initWithFrame:r], NSValueBinding, @0, [(NSSwitch *)c setState:1]);
    TRY("slider doubleValue", [[NSSlider alloc] initWithFrame:r], NSValueBinding, @0.25, [c setDoubleValue:0.5]);
    TRY("slider maxValue", [[NSSlider alloc] initWithFrame:r], NSMaxValueBinding, @2, [c setMaxValue:5]);
    TRY("stepper intValue", [[NSStepper alloc] initWithFrame:r], NSValueBinding, @1, [c setIntValue:5]);
    TRY("progress doubleValue", [[NSProgressIndicator alloc] initWithFrame:r], NSValueBinding, @1, [c setDoubleValue:5]);
    TRY("level doubleValue", [[NSLevelIndicator alloc] initWithFrame:r], NSValueBinding, @1, [c setDoubleValue:2]);
    TRY("image view image", [[NSImageView alloc] initWithFrame:r], NSValueBinding, nil, [c setImage:[NSImage imageNamed:NSImageNameFolder]]);
    TRY("date picker dateValue", [[NSDatePicker alloc] initWithFrame:r], NSValueBinding, [NSDate dateWithTimeIntervalSince1970:0], [c setDateValue:[NSDate dateWithTimeIntervalSince1970:86400]]);
    TRY("color well color", [[NSColorWell alloc] initWithFrame:r], NSValueBinding, [NSColor redColor], [c setColor:[NSColor blueColor]]);
    TRY("combo box stringValue", [[NSComboBox alloc] initWithFrame:r], NSValueBinding, @"one", [c setStringValue:@"two"]);
    id (^popup)(void) = ^id { NSPopUpButton *p = [[NSPopUpButton alloc] initWithFrame:r pullsDown:NO]; [p addItemsWithTitles:@[@"a", @"b", @"c"]]; return p; };
    TRY("pop-up index", popup(), NSSelectedIndexBinding, @0, [c selectItemAtIndex:2]);
    TRY("pop-up tag", ({ id p = popup(); [[p itemAtIndex:2] setTag:7]; p; }), NSSelectedTagBinding, @0, [c selectItemWithTag:7]);
    TRY("pop-up title", popup(), NSSelectedValueBinding, @"a", [c selectItemWithTitle:@"c"]);
    TRY("segments index", [NSSegmentedControl segmentedControlWithLabels:(@[@"a", @"b"]) trackingMode:0 target:nil action:NULL], NSSelectedIndexBinding, @0, [c setSelectedSegment:1]);
    TRY("text view string", [[NSTextView alloc] initWithFrame:r], NSValueBinding, @"one", [c setString:@"two"]);
    TRY("text view insertText", [[NSTextView alloc] initWithFrame:r], NSValueBinding, @"one", [c insertText:@"two" replacementRange:NSMakeRange(0, 3)]);
    TRY("menu item title", [[NSMenuItem alloc] init], NSTitleBinding, @"one", [c setTitle:@"two"]);
    TRY("menu item state", [[NSMenuItem alloc] init], NSValueBinding, @0, [(NSMenuItem *)c setState:1]);
    TRY("menu item hidden", [[NSMenuItem alloc] init], NSHiddenBinding, @NO, [(NSMenuItem *)c setHidden:YES]);
    TRY("window title", [[NSWindow alloc] initWithContentRect:r styleMask:1 backing:2 defer:YES], NSTitleBinding, @"one", [c setTitle:@"two"]);
    TRY("tab view index", ({ NSTabView *t = [[NSTabView alloc] initWithFrame:r]; for (int i = 0; i < 3; i++) [t addTabViewItem:[[NSTabViewItem alloc] initWithIdentifier:@(i)]]; t; }), NSSelectedIndexBinding, @0, [c selectTabViewItemAtIndex:2]);
    TRY("array controller selectionIndexes", [[NSArrayController alloc] initWithContent:(@[@1, @2, @3])], NSSelectionIndexesBinding, [NSIndexSet indexSetWithIndex:0], [c setSelectionIndex:2]);
    TRY("array controller content", [[NSArrayController alloc] init], NSContentArrayBinding, [NSMutableArray arrayWithObject:@1], [c addObject:@5]);
    TRY("object controller content", [[NSObjectController alloc] init], NSContentObjectBinding, @"one", [c setContent:@"two"]);
    TRY("table selectionIndexes", ({ NSTableView *t = [[NSTableView alloc] initWithFrame:r]; [t addTableColumn:[[NSTableColumn alloc] initWithIdentifier:@"x"]]; t; }), NSSelectionIndexesBinding, [NSIndexSet indexSet], [c selectRowIndexes:[NSIndexSet indexSetWithIndex:0] byExtendingSelection:NO]);
    TRY("own property", ({ Model *o = [Model new]; o; }), @"value", @"one", [c setValue:@"two"]);
    if (ASK("read only")) @try { NSTextField *c = [[NSTextField alloc] initWithFrame:r]; [c bind:NSValueBinding toObject:[Model new] withKeyPath:@"onlyRead" options:nil]; [c setStringValue:@"two"]; printf("read only: %s\n", [[c stringValue] UTF8String]); } @catch (NSException *e) { printf("read only raises %s\n", [[e name] UTF8String]); }
} return 0; }

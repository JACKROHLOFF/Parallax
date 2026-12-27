// CFLAGS: -framework AppKit
// clang -framework AppKit bindings-follow.m -o bindings-follow && ./bindings-follow > bindings-follow.macos
// Every binding of the Cocoa Bindings Reference that shows a single value: does the object follow the model it is bound to, at once and when the model changes?
// One line each: class, binding, what the object says after binding to the first value and after the model took the second one.
#import <AppKit/AppKit.h>
#include <stdio.h>

@interface Model : NSObject
@property (retain) id value;
@end
@implementation Model
@synthesize value;
@end

static NSString *shorten(id value) {
    if ([value isKindOfClass: [NSImage class]])
        return [NSString stringWithFormat: @"image %g", [(NSImage *) value size].width];
    if ([value isKindOfClass: [NSColor class]])
        return [NSString stringWithFormat: @"red %g", [[value colorUsingColorSpace: [NSColorSpace sRGBColorSpace]] redComponent]];
    if ([value isKindOfClass: [NSDate class]])
        return [NSString stringWithFormat: @"date %g", [value timeIntervalSinceReferenceDate]];
    if ([value isKindOfClass: [NSFont class]])
        return [NSString stringWithFormat: @"font %@ %g", [value familyName], [value pointSize]];
    if ([value isKindOfClass: [NSAttributedString class]])
        value = [value string];
    return [[value description] stringByReplacingOccurrencesOfString: @"\n" withString: @" "];
}

static void ask(NSObject *object, NSString *binding, id first, id second, id (^say)(void)) {
    @autoreleasepool {
        @try {
            Model *model = [Model new];
            model.value = first;
            [object bind: binding toObject: model withKeyPath: @"value" options: nil];
            NSString *a = shorten(say());
            model.value = second;
            NSString *b = shorten(say());
            printf("%s\t%s\t%s\t%s\n", object_getClassName(object), [binding UTF8String], [a UTF8String], [b UTF8String]);
            [object unbind: binding];
        } @catch (NSException *e) {
            printf("%s\t%s\traises %s\n", object_getClassName(object), [binding UTF8String], [[e name] UTF8String]);
        }
        fflush(stdout);
    }
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSRect r = NSMakeRect(0, 0, 200, 100);
        NSImage *one = [[NSImage alloc] initWithSize: NSMakeSize(11, 11)], *two = [[NSImage alloc] initWithSize: NSMakeSize(22, 22)];
        NSFont *small = [NSFont fontWithName: @"Helvetica" size: 9], *big = [NSFont fontWithName: @"Helvetica" size: 30];

        NSTabView *tabs = [[NSTabView alloc] initWithFrame: r];
        for (NSString *name in @[@"A", @"B", @"C"]) {
            NSTabViewItem *item = [[NSTabViewItem alloc] initWithIdentifier: name];
            [item setLabel: [name stringByAppendingString: @" label"]];
            [tabs addTabViewItem: item];
        }
        id (^selected)(void) = ^id { return [[tabs selectedTabViewItem] identifier]; };
        ask(tabs, @"selectedIdentifier", @"B", @"C", selected);
        ask(tabs, @"selectedIndex", @1, @0, selected);
        ask(tabs, @"selectedLabel", @"C label", @"B label", selected);
        ask(tabs, @"font", small, big, ^id { return [tabs font]; });

        NSBox *box = [[NSBox alloc] initWithFrame: r];
        ask(box, @"title", @"x", @"y", ^id { return [box title]; });
        NSButton *button = [NSButton checkboxWithTitle: @"t" target: nil action: NULL];
        ask(button, @"value", @1, @0, ^id { return @([button state]); });
        ask(button, @"title", @"x", @"y", ^id { return [button title]; });
        ask(button, @"alternateTitle", @"x", @"y", ^id { return [button alternateTitle]; });
        ask(button, @"image", one, two, ^id { return [button image]; });
        ask(button, @"alternateImage", one, two, ^id { return [button alternateImage]; });
        ask(button, @"transparent", @YES, @NO, ^id { return @([button isTransparent]); });
        ask(button, @"enabled", @NO, @YES, ^id { return @([button isEnabled]); });
        ask(button, @"hidden", @YES, @NO, ^id { return @([button isHidden]); });
        ask(button, @"toolTip", @"x", @"y", ^id { return [button toolTip]; });
        ask(button, @"font", small, big, ^id { return [button font]; });
        ask(button, @"fontSize", @9, @30, ^id { return [button font]; });
        ask(button, @"fontBold", @YES, @NO, ^id { return @([[NSFontManager sharedFontManager] traitsOfFont: [button font]] & NSBoldFontMask); });

        NSTextField *field = [NSTextField textFieldWithString: @""];
        ask(field, @"value", @"x", @"y", ^id { return [field stringValue]; });
        ask(field, @"displayPatternValue1", @"x", @"y", ^id { return [field stringValue]; });
        ask(field, @"editable", @NO, @YES, ^id { return @([field isEditable]); });
        ask(field, @"textColor", [NSColor redColor], [NSColor blackColor], ^id { return [field textColor]; });
        ask(field, @"alignment", @1, @2, ^id { return @([field alignment]); });
        ask(field, @"font", small, big, ^id { return [field font]; });
        NSTokenField *tokens = [[NSTokenField alloc] initWithFrame: r];
        ask(tokens, @"value", @[@"a", @"b"], @[@"c"], ^id { return [tokens objectValue]; });
        NSSearchField *search = [[NSSearchField alloc] initWithFrame: r];
        ask(search, @"value", @"x", @"y", ^id { return [search stringValue]; });
        NSComboBox *combo = [[NSComboBox alloc] initWithFrame: r];
        ask(combo, @"value", @"x", @"y", ^id { return [combo stringValue]; });
        ask(combo, @"contentValues", @[@"a", @"b"], @[@"c"], ^id { return @([combo numberOfItems]); });
        ask(combo, @"content", @[@"a", @"b"], @[@"c"], ^id { return @([combo numberOfItems]); });

        for (NSControl *c in @[[[NSSlider alloc] initWithFrame: r], [[NSStepper alloc] initWithFrame: r], [[NSLevelIndicator alloc] initWithFrame: r], [[NSProgressIndicator alloc] initWithFrame: r]]) {
            if ([c isKindOfClass: [NSProgressIndicator class]])
                [(NSProgressIndicator *) c setIndeterminate: NO];
            ask(c, @"maxValue", @50, @40, ^id { return [c valueForKey: @"maxValue"]; });
            ask(c, @"minValue", @5, @3, ^id { return [c valueForKey: @"minValue"]; });
            ask(c, @"value", @20, @30, ^id { return @([c doubleValue]); });
        }
        NSLevelIndicator *level = [[NSLevelIndicator alloc] initWithFrame: r];
        ask(level, @"warningValue", @5, @3, ^id { return @([level warningValue]); });
        ask(level, @"criticalValue", @5, @3, ^id { return @([level criticalValue]); });
        NSProgressIndicator *progress = [[NSProgressIndicator alloc] initWithFrame: r];
        ask(progress, @"isIndeterminate", @NO, @YES, ^id { return @([progress isIndeterminate]); });
        ask(progress, @"animate", @YES, @NO, ^id { return @"no way to see it"; });

        NSImageView *image = [[NSImageView alloc] initWithFrame: r];
        ask(image, @"value", one, two, ^id { return [image image]; });
        ask(image, @"data", [one TIFFRepresentation] ?: [NSData data], [NSData data], ^id { return [image image] != nil ? @"image" : @"none"; });
        NSColorWell *well = [[NSColorWell alloc] initWithFrame: r];
        ask(well, @"value", [NSColor redColor], [NSColor blackColor], ^id { return [well color]; });
        NSDatePicker *date = [[NSDatePicker alloc] initWithFrame: r];
        ask(date, @"value", [NSDate dateWithTimeIntervalSinceReferenceDate: 1e6], [NSDate dateWithTimeIntervalSinceReferenceDate: 2e6], ^id { return [date dateValue]; });
        ask(date, @"minDate", [NSDate dateWithTimeIntervalSinceReferenceDate: 1e6], [NSDate dateWithTimeIntervalSinceReferenceDate: 2e6], ^id { return [date minDate]; });
        ask(date, @"maxDate", [NSDate dateWithTimeIntervalSinceReferenceDate: 3e8], [NSDate dateWithTimeIntervalSinceReferenceDate: 4e8], ^id { return [date maxDate]; });

        NSPopUpButton *popup = [[NSPopUpButton alloc] initWithFrame: r pullsDown: NO];
        [popup addItemsWithTitles: @[@"a", @"b", @"c"]];
        for (NSInteger i = 0; i < 3; i++) {
            [[popup itemAtIndex: i] setTag: 10 + i];
            [[popup itemAtIndex: i] setRepresentedObject: [NSString stringWithFormat: @"object %ld", (long) i]];
        }
        id (^chosen)(void) = ^id { return [popup titleOfSelectedItem]; };
        ask(popup, @"selectedIndex", @1, @2, chosen);
        ask(popup, @"selectedTag", @10, @11, chosen);
        ask(popup, @"selectedValue", @"c", @"a", chosen);
        ask(popup, @"selectedObject", @"object 1", @"object 2", chosen);
        ask(popup, @"contentValues", @[@"x", @"y"], @[@"z"], ^id { return [[popup itemTitles] componentsJoinedByString: @","]; });
        ask(popup, @"content", @[@"x", @"y"], @[@"z"], ^id { return [[popup itemTitles] componentsJoinedByString: @","]; });

        NSSegmentedControl *segments = [NSSegmentedControl segmentedControlWithLabels: @[@"a", @"b", @"c"] trackingMode: NSSegmentSwitchTrackingSelectOne target: nil action: NULL];
        for (NSInteger i = 0; i < 3; i++)
            [[segments cell] setTag: 10 + i forSegment: i];
        ask(segments, @"selectedIndex", @1, @2, ^id { return @([segments selectedSegment]); });
        ask(segments, @"selectedLabel", @"a", @"b", ^id { return @([segments selectedSegment]); });
        ask(segments, @"selectedTag", @12, @10, ^id { return @([segments selectedSegment]); });

        NSTextView *view = [[NSTextView alloc] initWithFrame: r];
        ask(view, @"value", @"x", @"y", ^id { return [view string]; });
        ask(view, @"attributedString", [[NSAttributedString alloc] initWithString: @"x"], [[NSAttributedString alloc] initWithString: @"y"], ^id { return [view string]; });
        ask(view, @"data", [@"{\\rtf1 x}" dataUsingEncoding: NSASCIIStringEncoding], [@"{\\rtf1 y}" dataUsingEncoding: NSASCIIStringEncoding], ^id { return [view string]; });
        ask(view, @"editable", @NO, @YES, ^id { return @([view isEditable]); });
        ask(view, @"hidden", @YES, @NO, ^id { return @([view isHidden]); });

        NSWindow *window = [[NSWindow alloc] initWithContentRect: r styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: YES];
        [window setReleasedWhenClosed: NO];
        ask(window, @"title", @"x", @"y", ^id { return [window title]; });
        ask(window, @"documentEdited", @YES, @NO, ^id { return @([window isDocumentEdited]); });
        ask(window, @"representedFilename", @"/tmp", @"/usr", ^id { return [window representedFilename]; });
        ask(window, @"miniwindowTitle", @"x", @"y", ^id { return [window miniwindowTitle]; });
        ask(window, @"displayPatternTitle1", @"x", @"y", ^id { return [window title]; });
        ask(window, @"visible", @YES, @NO, ^id { return @([window isVisible]); });

        NSMenuItem *item = [[NSMenuItem alloc] initWithTitle: @"t" action: NULL keyEquivalent: @""];
        ask(item, @"title", @"x", @"y", ^id { return [item title]; });
        ask(item, @"value", @1, @0, ^id { return @([item state]); });
        ask(item, @"enabled", @NO, @YES, ^id { return @([item isEnabled]); });
        ask(item, @"hidden", @YES, @NO, ^id { return @([item isHidden]); });
        ask(item, @"image", one, two, ^id { return [item image]; });

        NSTableColumn *column = [[NSTableColumn alloc] initWithIdentifier: @"c"];
        ask(column, @"headerTitle", @"x", @"y", ^id { return [[column headerCell] stringValue]; });
        ask(column, @"width", @77, @88, ^id { return @([column width]); });
        ask(column, @"minWidth", @7, @8, ^id { return @([column minWidth]); });
        ask(column, @"maxWidth", @700, @800, ^id { return @([column maxWidth]); });
        ask(column, @"editable", @NO, @YES, ^id { return @([column isEditable]); });
        ask(column, @"hidden", @YES, @NO, ^id { return @([column isHidden]); });
        NSTableView *table = [[NSTableView alloc] initWithFrame: r];
        ask(table, @"rowHeight", @33, @44, ^id { return @([table rowHeight]); });
        NSCollectionView *collection = [[NSCollectionView alloc] initWithFrame: r];
        ask(collection, @"content", @[@"a", @"b"], @[@"c"], ^id { return @([[collection content] count]); });
        NSPathControl *path = [[NSPathControl alloc] initWithFrame: r];
        ask(path, @"value", [NSURL fileURLWithPath: @"/usr"], [NSURL fileURLWithPath: @"/tmp"], ^id { return [[path URL] path]; });
        NSSwitch *toggle = [[NSSwitch alloc] initWithFrame: r];
        ask(toggle, @"value", @1, @0, ^id { return @([toggle state]); });
        NSScroller *scroller = [[NSScroller alloc] initWithFrame: r];
        ask(scroller, @"value", @0.5, @0.25, ^id { return @([scroller doubleValue]); });
        NSMatrix *matrix = [[NSMatrix alloc] initWithFrame: r mode: NSRadioModeMatrix cellClass: [NSButtonCell class] numberOfRows: 3 numberOfColumns: 1];
        for (NSInteger i = 0; i < 3; i++) {
            [[matrix cellAtRow: i column: 0] setTag: 10 + i];
            [[matrix cellAtRow: i column: 0] setTitle: [NSString stringWithFormat: @"cell %ld", (long) i]];
        }
        ask(matrix, @"selectedIndex", @1, @2, ^id { return @([matrix selectedRow]); });
        ask(matrix, @"selectedTag", @10, @11, ^id { return @([matrix selectedRow]); });
        ask(matrix, @"selectedValue", @"cell 2", @"cell 0", ^id { return @([matrix selectedRow]); });
    }
    return 0;
}

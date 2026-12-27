// Does a value that the program (not the user) puts into a bound control reach the model? Asked for a text field, a check box, a slider, a stepper,
// a pop-up button and an image view, through the control's setter and through its cell's. Darling now answers "no" for the control's setters.
#import <Cocoa/Cocoa.h>

@interface Model : NSObject
@property (copy) id value;
@property int sets;
@end
@implementation Model
@synthesize value = _value;
- (void)setValue:(id)value { _sets++; _value = [value copy]; }
- (id)value { return _value; }
@end

static void ask(NSString *name, NSView *view, NSString *binding, id first, void (^change)(void)) {
    Model *model = [Model new];
    model.value = first; model.sets = 0;
    [view bind:binding toObject:model withKeyPath:@"value" options:nil];
    @try { change(); } @catch (NSException *e) { printf("raises "); }
    printf("%s: %d sets, model %s\n", name.UTF8String, model.sets, [model.value isEqual:first] ? "unchanged" : "changed");
    [view unbind:binding];
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSRect r = NSMakeRect(0, 0, 150, 24);
        NSTextField *field = [[NSTextField alloc] initWithFrame:r];
        ask(@"field setStringValue", field, NSValueBinding, @"a", ^{ field.stringValue = @"b"; });
        ask(@"field setObjectValue", field, NSValueBinding, @"a", ^{ field.objectValue = @"b"; });
        ask(@"field cell setStringValue", field, NSValueBinding, @"a", ^{ [field.cell setStringValue:@"b"]; });
        NSButton *box = [NSButton checkboxWithTitle:@"box" target:nil action:NULL];
        ask(@"box setState", box, NSValueBinding, @NO, ^{ box.state = 1; });
        ask(@"box setIntValue", box, NSValueBinding, @NO, ^{ box.intValue = 1; });
        ask(@"box cell setState", box, NSValueBinding, @NO, ^{ [box.cell setState:1]; });
        ask(@"box performClick", box, NSValueBinding, @NO, ^{ [box performClick:nil]; });
        NSSlider *slider = [[NSSlider alloc] initWithFrame:r];
        ask(@"slider setDoubleValue", slider, NSValueBinding, @0, ^{ slider.doubleValue = 0.5; });
        ask(@"slider cell setDoubleValue", slider, NSValueBinding, @0, ^{ [slider.cell setDoubleValue:0.5]; });
        NSStepper *stepper = [[NSStepper alloc] initWithFrame:r];
        ask(@"stepper setIntegerValue", stepper, NSValueBinding, @0, ^{ stepper.integerValue = 5; });
        NSPopUpButton *popup = [[NSPopUpButton alloc] initWithFrame:r pullsDown:NO];
        [popup addItemsWithTitles:@[@"a", @"b"]];
        ask(@"popup selectItemAtIndex", popup, NSSelectedIndexBinding, @0, ^{ [popup selectItemAtIndex:1]; });
        ask(@"popup selectItemWithTitle", popup, NSSelectedValueBinding, @"a", ^{ [popup selectItemWithTitle:@"b"]; });
        NSDatePicker *date = [[NSDatePicker alloc] initWithFrame:r];
        ask(@"date setDateValue", date, NSValueBinding, [NSDate dateWithTimeIntervalSince1970:0], ^{ date.dateValue = [NSDate dateWithTimeIntervalSince1970:86400]; });
        NSColorWell *well = [[NSColorWell alloc] initWithFrame:r];
        ask(@"well setColor", well, NSValueBinding, NSColor.redColor, ^{ well.color = NSColor.blueColor; });
        NSTextView *text = [[NSTextView alloc] initWithFrame:r];
        ask(@"text setString", text, NSValueBinding, @"a", ^{ text.string = @"b"; });
    }
    return 0;
}

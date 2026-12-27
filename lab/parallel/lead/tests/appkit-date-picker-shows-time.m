// clang -framework AppKit appkit-date-picker-shows-time.m -o t && ./t
// A date picker shows each part that -datePickerElements asks for. Changing one part leaves the others as they are.
// Documented: NSDatePickerElementFlags; the width with and without a time is macOS 27.3's order of size (compat/asked/control-sizes.m: 187 points with both).
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
#define CHECK(what, ...) do { if (!(what)) { failures++; printf("FAIL line %d: %s ", __LINE__, #what); printf("" __VA_ARGS__); putchar('\n'); } } while (0)

static CGFloat width(NSDatePicker *p, NSDatePickerElementFlags f) { [p setDatePickerElements: f]; return [p intrinsicContentSize].width; }
static void press(NSDatePicker *p, NSWindow *w, NSPoint at) {
    at = [p convertPoint: at toView: nil];
    NSEvent *up = [NSEvent mouseEventWithType: NSEventTypeLeftMouseUp location: at modifierFlags: 0 timestamp: 0 windowNumber: [w windowNumber] context: nil eventNumber: 0 clickCount: 1 pressure: 0];
    NSEvent *down = [NSEvent mouseEventWithType: NSEventTypeLeftMouseDown location: at modifierFlags: 0 timestamp: 0 windowNumber: [w windowNumber] context: nil eventNumber: 0 clickCount: 1 pressure: 1];
    [NSApp postEvent: up atStart: YES];
    [p mouseDown: down];
}

int main(void) { @autoreleasepool {
    [NSApplication sharedApplication];
    NSDatePicker *p = [[NSDatePicker alloc] initWithFrame: NSMakeRect(20, 20, 260, 28)];
    NSCalendar *c = [NSCalendar calendarWithIdentifier: NSCalendarIdentifierGregorian];
    [c setTimeZone: [NSTimeZone timeZoneWithName: @"UTC"]];
    [p setCalendar: c]; [p setLocale: [NSLocale localeWithLocaleIdentifier: @"en_US"]];
    CGFloat both = width(p, NSDatePickerElementFlagYearMonthDay | NSDatePickerElementFlagHourMinuteSecond), day = width(p, NSDatePickerElementFlagYearMonthDay), month = width(p, NSDatePickerElementFlagYearMonth),
            time = width(p, NSDatePickerElementFlagHourMinuteSecond), minutes = width(p, NSDatePickerElementFlagHourMinute), none = width(p, 0);
    CHECK(both > day + 50 && both > time + 50, "%g %g %g", both, day, time);
    CHECK(month > none + 30 && month < day, "%g %g %g", month, day, none);
    CHECK(minutes > none + 30 && minutes < time, "%g %g %g", minutes, time, none);

    // the arrows change the day, and the time stays
    NSWindow *w = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 300, 80) styleMask: NSWindowStyleMaskTitled backing: NSBackingStoreBuffered defer: NO];
    [[w contentView] addSubview: p]; [w makeKeyAndOrderFront: nil];
    NSDateComponents *d = [[NSDateComponents alloc] init];
    [d setYear: 2026]; [d setMonth: 3]; [d setDay: 14]; [d setHour: 21]; [d setMinute: 5]; [d setSecond: 9];
    [p setDatePickerElements: NSDatePickerElementFlagYearMonthDay | NSDatePickerElementFlagHourMinuteSecond];
    NSDate *was = [c dateFromComponents: d];
    [p setDateValue: was]; [p sizeToFit];
    NSRect b = [p bounds];
    BOOL flipped = [p isFlipped];
    press(p, w, NSMakePoint(8, NSMidY(b))); // the first part, the month
    press(p, w, NSMakePoint(NSMaxX(b) - 5, flipped ? NSMidY(b) - 5 : NSMidY(b) + 5));
    NSDateComponents *now = [c components: NSCalendarUnitYear | NSCalendarUnitMonth | NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute | NSCalendarUnitSecond fromDate: [p dateValue]];
    CHECK([now month] == 4 && [now day] == 14 && [now year] == 2026, "%ld/%ld/%ld", (long) [now month], (long) [now day], (long) [now year]);
    CHECK([now hour] == 21 && [now minute] == 5 && [now second] == 9, "%ld:%ld:%ld", (long) [now hour], (long) [now minute], (long) [now second]);
    printf(failures ? "%d FAILED\n" : "PASS\n", failures);
    return failures != 0;
} }

// Date components with the same parts are equal, and so are calendars with the same settings. Each part counts; some are not in the hash. As observed on macOS 27.3.1 (factory/objc/learned, "equal").
#import <Foundation/Foundation.h>
#include <stdio.h>

static int failures;
static void expect(BOOL ok, const char *what) { if (!ok) { fprintf(stderr, "FAIL: %s\n", what); failures++; } }

int main(void) { @autoreleasepool {
    NSDateComponents *a = [[[NSDateComponents alloc] init] autorelease], *b = [[[NSDateComponents alloc] init] autorelease];
    static const char *const parts[] = {"era", "year", "month", "day", "hour", "minute", "second", "nanosecond", "weekday", "weekdayOrdinal", "quarter", "weekOfMonth", "weekOfYear", "yearForWeekOfYear", "dayOfYear", "leapMonth", "repeatedDay"};

    expect([a isEqual: b] && [a hash] == [b hash], "empty ones");
    expect(![a isEqual: @"3"] && ![a isEqual: nil], "nothing else");
    for (unsigned i = 0; i < sizeof(parts) / sizeof(*parts); i++) {
        NSString *part = [NSString stringWithUTF8String: parts[i]]; id value = i < 15 ? [NSNumber numberWithInteger: 3] : [NSNumber numberWithBool: YES];
        [b setValue: value forKey: part]; expect(![a isEqual: b], parts[i]);
        [a setValue: value forKey: part]; expect([a isEqual: b] && [a hash] == [b hash], parts[i]);
        expect([[[a copy] autorelease] isEqual: a], "a copy");
    }
    NSCalendar *c = [NSCalendar calendarWithIdentifier: NSCalendarIdentifierGregorian], *d = [NSCalendar calendarWithIdentifier: NSCalendarIdentifierGregorian];
    [b setCalendar: c]; expect(![a isEqual: b], "calendar");
    [a setCalendar: d]; expect([a isEqual: b] && [a hash] == [b hash], "another calendar of the same kind");
    [b setTimeZone: [NSTimeZone timeZoneWithName: @"Europe/Paris"]]; expect(![a isEqual: b], "time zone");
    [a setTimeZone: [NSTimeZone timeZoneWithName: @"Europe/Paris"]]; expect([a isEqual: b], "the same time zone");

#define STEP(WHAT, SET) do { NSCalendar *x = d; SET; expect(![c isEqual: d] && [c hash] == [d hash], WHAT); x = c; SET; expect([c isEqual: d], WHAT); } while (0)
    expect([c isEqual: d] && [[[c copy] autorelease] isEqual: c], "calendars");
    STEP("locale", [x setLocale: [NSLocale localeWithLocaleIdentifier: @"fr_FR"]]);
    STEP("zone", [x setTimeZone: [NSTimeZone timeZoneWithName: @"Asia/Tokyo"]]);
    STEP("first weekday", [x setFirstWeekday: 3]);
    STEP("least days", [x setMinimumDaysInFirstWeek: 3]);
    expect(![c isEqual: [NSCalendar calendarWithIdentifier: NSCalendarIdentifierBuddhist]], "another kind");
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures != 0;
} }

// day-change-is-told.m: NSCalendarDayChangedNotification comes when the system's day changes (NSCalendar.h). Start it less than a minute before midnight of the
// system's time zone; it waits until the calendar's day is another one and ten seconds more. Ends with 0 if the notice came, 1 if not, 2 if no midnight came.
#import <Foundation/Foundation.h>
int main(void) { @autoreleasepool {
    __block int told = 0; NSCalendar *c = [NSCalendar currentCalendar]; NSInteger first = [c component:NSCalendarUnitDay fromDate:[NSDate date]], now = first;
    [[NSNotificationCenter defaultCenter] addObserverForName:NSCalendarDayChangedNotification object:nil queue:nil usingBlock:^(NSNotification *n) { told++; }];
    NSDate *end = [NSDate dateWithTimeIntervalSinceNow:90], *stop = end;
    while ([stop timeIntervalSinceNow] > 0) { @autoreleasepool { [[NSRunLoop currentRunLoop] runMode:NSDefaultRunLoopMode beforeDate:[NSDate dateWithTimeIntervalSinceNow:0.2]]; [NSThread sleepForTimeInterval:0.05]; }
        NSInteger d = [[NSCalendar currentCalendar] component:NSCalendarUnitDay fromDate:[NSDate date]]; if (d != first && now == first) { now = d; stop = [[NSDate dateWithTimeIntervalSinceNow:10] retain]; } }
    printf("zone %s, day %ld, then %ld; told %d times\n", [[[NSTimeZone systemTimeZone] name] UTF8String], (long)first, (long)now, told);
    if (now == first) { puts("SKIP no midnight came"); return 2; } puts(told ? "PASS" : "FAIL the change of the day isn't told"); return !told; } }

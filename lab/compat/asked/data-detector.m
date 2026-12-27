// What NSDataDetector finds in 100 short texts. A date is printed as the number of days from today and the time of day, so that the answer doesn't depend on when it is asked.
#import <Foundation/Foundation.h>
static void ask(NSDataDetector *d, NSString *t) {
  printf("%s\n", [[t stringByReplacingOccurrencesOfString:@"\n" withString:@"\\n"] UTF8String]);
  NSCalendar *c = [NSCalendar calendarWithIdentifier:NSCalendarIdentifierGregorian]; NSDate *today = [c startOfDayForDate:[NSDate date]];
  for (NSTextCheckingResult *r in [d matchesInString:t options:0 range:NSMakeRange(0, t.length)]) {
    NSMutableString *s = [NSMutableString stringWithFormat:@"   '%@' ", [[t substringWithRange:r.range] stringByReplacingOccurrencesOfString:@"\n" withString:@"\\n"]];
    if (r.resultType == NSTextCheckingTypeLink) [s appendFormat:@"link %@", r.URL.absoluteString];
    else if (r.resultType == NSTextCheckingTypePhoneNumber) [s appendFormat:@"phone %@", r.phoneNumber];
    else if (r.resultType == NSTextCheckingTypeDate) {
      NSDateComponents *p = [c components:NSCalendarUnitYear | NSCalendarUnitMonth | NSCalendarUnitDay | NSCalendarUnitHour | NSCalendarUnitMinute | NSCalendarUnitSecond fromDate:r.date];
      [s appendFormat:@"date %04ld-%02ld-%02ld (today %+ld) %02ld:%02ld:%02ld zone %@ for %g s", (long)p.year, (long)p.month, (long)p.day, (long)[c components:NSCalendarUnitDay fromDate:today toDate:[c startOfDayForDate:r.date] options:0].day,
        (long)p.hour, (long)p.minute, (long)p.second, r.timeZone ? [NSString stringWithFormat:@"%ld", (long)r.timeZone.secondsFromGMT] : @"none", r.duration]; }
    else { NSMutableArray *a = [NSMutableArray array]; for (NSString *k in [r.components.allKeys sortedArrayUsingSelector:@selector(compare:)]) [a addObject:[NSString stringWithFormat:@"%@=%@", k, r.components[k]]];
      [s appendFormat:@"%@ %@", r.resultType == NSTextCheckingTypeAddress ? @"address" : r.resultType == NSTextCheckingTypeTransitInformation ? @"transit" : [NSString stringWithFormat:@"type %llx", (unsigned long long)r.resultType], [a componentsJoinedByString:@"; "]]; }
    printf("%s\n", s.UTF8String);
  }
}
int main(void) { @autoreleasepool {
  setvbuf(stdout, NULL, _IOLBF, 0); [NSTimeZone setDefaultTimeZone:[NSTimeZone timeZoneWithName:@"America/New_York"]];
  NSDataDetector *d = [NSDataDetector dataDetectorWithTypes:NSTextCheckingAllTypes error:NULL];
  printf("today is weekday %ld, locale %s\n", (long)[[NSCalendar currentCalendar] component:NSCalendarUnitWeekday fromDate:[NSDate date]], [[[NSLocale currentLocale] localeIdentifier] UTF8String]);
  for (NSString *t in @[
    // links
    @"See http://example.com.", @"(https://example.com/a_(b))", @"<https://example.com/x?a=b&c=d#e>", @"www.example.com/path, and more", @"example.com", @"Write to example.org/a/b.", @"sub.example.co.uk is it", @"HTTP://EXAMPLE.COM",
    @"bob@example.com", @"mailto:bob@example.com", @"Bob <bob.b+c@mail.example.com>, hello", @"ftp://ftp.example.com/x", @"file:///etc/hosts", @"tel:+14155552671", @"myapp://open/thing", @"readme.md", @"main.py", @"script.sh and a.txt",
    @"end of a sentence.In the next", @"e.g. this i.e. that", @"192.168.1.1", @"http://192.168.1.1:8080/", @"localhost:3000", @"http://localhost:3000/a", @"münchen.de", @"http://例え.jp/日本", @"\"http://example.com\"", @"http://example.com/a b", @"http://", @"example.com:8080/x", @"apple.news", @"foo.bar.baz", @"https://example.com!", @"https://example.com/a,b",
    // phone numbers
    @"(415) 555-2671", @"415-555-2671", @"415.555.2671", @"4155552671", @"1-800-555-0199", @"+1 415 555 2671", @"555-2671", @"5552671", @"+49 30 123456", @"030 123456", @"030/1234567", @"0171 2345678", @"+44 20 7946 0958", @"020 7946 0958", @"415-555-2671 x123", @"415-555-2671 ext. 12", @"911", @"12345", @"1234 5678 9012 3456", @"order 123-456-789", @"$415.55", @"version 10.15.7",
    // dates
    @"March 3, 2025", @"3 March 2025", @"March 3rd", @"3/4/2025", @"3/4/25", @"3/4", @"2025-03-04", @"2025-03-04T17:30:00Z", @"2025-03-04 17:30:00 +0100", @"04.03.2025", @"13/12/2025", @"Monday, March 3, 2025 at 5:30 PM", @"5:30 pm on March 3, 2025", @"5:30 pm", @"17:30", @"5pm", @"noon", @"midnight", @"today", @"tonight", @"tonight at 8", @"tomorrow", @"tomorrow at noon", @"yesterday", @"Monday", @"next Monday", @"this Friday", @"last Friday", @"next week",
    @"in 3 days", @"March 2025", @"March", @"in the morning", @"tomorrow morning", @"from 3pm to 5pm", @"3-5pm", @"March 3 to March 5, 2025", @"March 3-5, 2025", @"Friday 3pm EST", @"5:30 pm PST", @"Feb 30, 2025", @"Christmas", @"at 5 o'clock", @"3. März 2025", @"morgen um 15 Uhr", @"you may 5 times", @"Sat", @"Dec 25",
    // addresses and flights
    @"1 Infinite Loop, Cupertino, CA 95014", @"1 Infinite Loop\nCupertino, CA 95014\nUSA", @"1600 Pennsylvania Avenue NW, Washington, DC 20500", @"123 Main St", @"123 Main St, Springfield", @"Hauptstraße 5, 10115 Berlin", @"10 Downing Street, London SW1A 2AA", @"5 people in the Street",
    @"UA 123", @"United 123", @"Flight UA 123", @"Lufthansa flight 400", @"LH400",
    @"Meet bob@example.com at 1 Infinite Loop, Cupertino, CA 95014 on March 3, 2025 at 5:30 pm, call 415-555-2671 or see www.example.com."]) ask(d, t);
  NSDataDetector *p = [NSDataDetector dataDetectorWithTypes:NSTextCheckingTypePhoneNumber error:NULL]; printf("phone numbers only\n"); ask(p, @"04.03.2025"); ask(p, @"2025-03-04"); ask(p, @"http://example.com/415-555-2671");
  printf("%s %s %d %lu\n", d.pattern.UTF8String, d.description.UTF8String[0] == '<' ? "<" : "other", [NSDataDetector supportsSecureCoding], (unsigned long)[d numberOfMatchesInString:@"a www.example.com b" options:0 range:NSMakeRange(0, 19)]);
} return 0; }

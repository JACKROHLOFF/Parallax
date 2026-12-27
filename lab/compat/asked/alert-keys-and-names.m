// What an alert's buttons answer to on the keyboard, how requests describe themselves, and what the time zones that programs ask for by their short names are called. Build: clang -framework Cocoa alert-keys-and-names.m
#import <Cocoa/Cocoa.h>
static NSString *key(NSButton *b) { NSMutableString *s = [NSMutableString string]; NSString *k = [b keyEquivalent]; for (NSUInteger i = 0; i < [k length]; i++) [s appendFormat:@"%x ", [k characterAtIndex:i]]; return [NSString stringWithFormat:@"'%@' key %@mask %lx tag %ld", [b title], s, (unsigned long)[b keyEquivalentModifierMask], (long)[b tag]]; }
static void alert(NSArray *titles) {
	NSAlert *a = [[NSAlert alloc] init]; printf("alert\n");
	for (NSString *t in titles) { NSButton *b = [a addButtonWithTitle:t]; printf("  at once %s\n", [key(b) UTF8String]); }
	[a layout]; for (NSButton *b in [a buttons]) printf("  laid out %s\n", [key(b) UTF8String]);
	printf("  default cell %s\n", [[[a window] defaultButtonCell] title] ? [[[[a window] defaultButtonCell] title] UTF8String] : "none");
}
int main(void) {
	setvbuf(stdout, NULL, _IOLBF, 0); NSAutoreleasePool *p = [[NSAutoreleasePool alloc] init]; [NSApplication sharedApplication];
	alert(@[]); alert(@[ @"OK" ]); alert(@[ @"OK", @"Cancel" ]); alert(@[ @"Cancel", @"OK" ]); alert(@[ @"Cancel" ]); alert(@[ @"Save", @"Cancel", @"Don't Save" ]); alert(@[ @"Save", @"Don\u2019t Save", @"Cancel" ]);
	alert(@[ @"A", @"B", @"C", @"D" ]); alert(@[ @"Delete", @"cancel", @"Don't save" ]); alert(@[ @"Abbrechen", @"Nicht sichern" ]);
	NSMutableURLRequest *r = [[NSMutableURLRequest alloc] init]; NSString *(^say)(id) = ^(id o) { NSMutableString *s = [NSMutableString stringWithString:[o description] ?: @"nil"]; NSRange x; while ((x = [s rangeOfString:@"0x[0-9a-f]{5,}" options:NSRegularExpressionSearch]).length) [s replaceCharactersInRange:x withString:@"ADDRESS"]; return s; };
	printf("%s\n", [say(r) UTF8String]); [r setURL:[NSURL URLWithString:@"https://example.org/a b?c=d#e"]]; printf("%s\n", [say(r) UTF8String]); [r setURL:[NSURL URLWithString:@"https://example.org/a?c=d#e"]]; [r setHTTPMethod:@"POST"]; [r setValue:@"x" forHTTPHeaderField:@"Y"]; printf("%s\n", [say(r) UTF8String]);
	printf("%s\n", [say([[r copy] autorelease]) UTF8String]); printf("%s\n", [[say([NSURLRequest requestWithURL:[NSURL URLWithString:@"b" relativeToURL:[NSURL URLWithString:@"https://example.org/a/"]]]) stringByReplacingOccurrencesOfString:@"\n" withString:@"|"] UTF8String]); printf("%s\n", [[r debugDescription] length] ? "" : "empty");
	for (NSString *n in @[ @"UTC", @"GMT", @"PST", @"EST", @"CET", @"Z", @"GMT+2", @"UTC+2", @"utc", @"Etc/UTC", @"Europe/Paris", @"GMT+0530" ]) {
		NSTimeZone *a = [NSTimeZone timeZoneWithAbbreviation:n], *b = [NSTimeZone timeZoneWithName:n], *c = [[[NSTimeZone alloc] initWithName:n] autorelease];
		printf("%s: abbreviation %s, name %s, init %s | %s %ld\n", [n UTF8String], [[a name] UTF8String] ?: "nil", [[b name] UTF8String] ?: "nil", [[c name] UTF8String] ?: "nil", [[b abbreviation] UTF8String] ?: "nil", (long)[b secondsFromGMT]);
	}
	printf("0 seconds: %s, 3600: %s, abbreviations %s\n", [[[NSTimeZone timeZoneForSecondsFromGMT:0] name] UTF8String], [[[NSTimeZone timeZoneForSecondsFromGMT:3600] name] UTF8String], [[[NSTimeZone abbreviationDictionary] objectForKey:@"UTC"] UTF8String]);
	[p drain]; return 0;
}

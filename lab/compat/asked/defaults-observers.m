#import <Foundation/Foundation.h>
static int depth, calls;
@interface W : NSObject { @public const char *n; int mode; } @end
@implementation W
- (void)observeValueForKeyPath:(NSString *)k ofObject:(id)o change:(NSDictionary *)c context:(void *)x { calls++; depth++; if (depth < 8) printf("  %s told at depth %d: %s old %s new %s, reads %s\n", n, depth, k.UTF8String, [c[@"old"] description].UTF8String, [c[@"new"] description].UTF8String, [[o objectForKey:k] description].UTF8String); if (mode && depth < 20) [o setObject:mode == 1 ? c[@"new"] : [NSString stringWithFormat:@"%d", calls] forKey:k]; depth--; }
@end
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); NSUserDefaults *d = NSUserDefaults.standardUserDefaults; NSString *me = NSBundle.mainBundle.bundleIdentifier; printf("bundle %s\n", me ? "there" : "none");
 [d removeObjectForKey:@"k"]; [d removeObjectForKey:@"l"]; [d removeObjectForKey:@"m"]; int all = 3;
 W *a = [W new]; a->n = "writes the same"; a->mode = 1; [d addObserver:a forKeyPath:@"k" options:all context:NULL]; [d setObject:@"x" forKey:@"k"]; printf("calls %d\n", calls); [d removeObserver:a forKeyPath:@"k"];
 calls = 0; __block int told = 0, deep = 0, most = 0; id t = [NSNotificationCenter.defaultCenter addObserverForName:NSUserDefaultsDidChangeNotification object:nil queue:nil usingBlock:^(NSNotification *n) { told++; deep++; if (deep > most) most = deep; if (told < 50) [d setObject:@"same" forKey:@"l"]; deep--; }];
 [d setObject:@"y" forKey:@"k"]; printf("a notification whose observer writes: told %d (of at most 50), depth %d\n", told, most); [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.3]]; printf("later: told %d, depth %d\n", told, most); [NSNotificationCenter.defaultCenter removeObserver:t];
 W *b = [W new]; b->n = "plain"; [d addObserver:b forKeyPath:@"k" options:all context:NULL]; [d addObserver:b forKeyPath:@"m" options:all context:NULL];
 [NSNotificationCenter.defaultCenter addObserverForName:NSUserDefaultsDidChangeNotification object:nil queue:nil usingBlock:^(NSNotification *n) { printf("  notification\n"); }];
 #define DO(s) printf("%s\n", #s); s; [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.15]];
 if (me) { DO([d setPersistentDomain:(@{@"k": @"whole", @"m": @5}) forName:me]) DO([d setPersistentDomain:(@{@"k": @"whole"}) forName:me]) DO([d removePersistentDomainForName:me]) }
 DO([d registerDefaults:@{@"k": @"registered"}]) DO([d registerDefaults:@{@"k": @"registered"}]) DO([d registerDefaults:@{@"other": @1}]) printf("still %s\n", [[d objectForKey:@"k"] UTF8String]); DO([d removeVolatileDomainForName:NSRegistrationDomain]) DO([d setVolatileDomain:@{@"k": @"argument"} forName:NSArgumentDomain]) DO([d addSuiteNamed:@"org.example.other"]) DO([d synchronize])
 NSUserDefaults *g = [[NSUserDefaults alloc] initWithSuiteName:@"org.example.added"]; [g removeObjectForKey:@"m"]; [d addSuiteNamed:@"org.example.added"]; DO([g setObject:@"through a suite" forKey:@"m"]) [g removeObjectForKey:@"m"];
 DO(CFPreferencesSetValue(CFSTR("m"), CFSTR("any app"), kCFPreferencesAnyApplication, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)) DO(CFPreferencesSetValue(CFSTR("m"), NULL, kCFPreferencesAnyApplication, kCFPreferencesCurrentUser, kCFPreferencesAnyHost))
 DO(CFPreferencesSetMultiple((CFDictionaryRef)@{@"m": @"many"}, NULL, kCFPreferencesCurrentApplication, kCFPreferencesCurrentUser, kCFPreferencesAnyHost))
 [d removeObjectForKey:@"k"]; [d removeObjectForKey:@"l"]; [d removeObjectForKey:@"m"]; [d synchronize]; } }

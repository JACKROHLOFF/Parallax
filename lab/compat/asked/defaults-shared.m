#import <Foundation/Foundation.h>
@interface W : NSObject @end
@implementation W
- (void)observeValueForKeyPath:(NSString *)k ofObject:(id)o change:(NSDictionary *)c context:(void *)x { printf("  %s: old %s new %s, object answers %s, first asked by %s\n", c[@"notificationIsPrior"] ? "prior" : "told", [c[@"old"] description].UTF8String, [c[@"new"] description].UTF8String, [[o objectForKey:k] description].UTF8String, x); }
@end
#define SHOW(o, k) printf("%s %s: %s\n", #o, k.UTF8String, [[[o objectForKey:k] description] UTF8String])
int main(void) { @autoreleasepool { setvbuf(stdout, NULL, _IOLBF, 0); NSUserDefaults *d = NSUserDefaults.standardUserDefaults, *e = [NSUserDefaults new], *s = [[NSUserDefaults alloc] initWithSuiteName:@"org.example.shared"];
 for (id k in @[@"r", @"v", @"g"]) { [d removeObjectForKey:k]; [s removeObjectForKey:k]; }
 [d registerDefaults:@{@"r": @"by standard"}]; SHOW(d, @"r"); SHOW(e, @"r"); SHOW(s, @"r"); NSUserDefaults *late = [[NSUserDefaults alloc] initWithSuiteName:@"org.example.late"]; SHOW(late, @"r");
 [s registerDefaults:@{@"r": @"by suite", @"r2": @2}]; SHOW(d, @"r"); SHOW(e, @"r"); SHOW(s, @"r"); SHOW(d, @"r2"); SHOW(late, @"r2");
 [d setVolatileDomain:@{@"v": @"volatile"} forName:@"mine"]; SHOW(d, @"v"); SHOW(e, @"v"); printf("names %s | %s | %s\n", [[[d.volatileDomainNames sortedArrayUsingSelector:@selector(compare:)] componentsJoinedByString:@","] UTF8String], [[[e.volatileDomainNames sortedArrayUsingSelector:@selector(compare:)] componentsJoinedByString:@","] UTF8String], [[[s.volatileDomainNames sortedArrayUsingSelector:@selector(compare:)] componentsJoinedByString:@","] UTF8String]);
 printf("domain read by another %s\n", [[[e volatileDomainForName:@"mine"] description] UTF8String]);
 [d setVolatileDomain:@{@"other": @1} forName:@"mine"]; printf("set twice: %s\n", [[[[d volatileDomainForName:@"mine"] allKeys] componentsJoinedByString:@","] UTF8String]);
 [d setVolatileDomain:@{@"v": @"argument"} forName:NSArgumentDomain]; SHOW(d, @"v"); SHOW(e, @"v"); SHOW(s, @"v");
 [d removeVolatileDomainForName:NSArgumentDomain]; SHOW(d, @"v"); SHOW(s, @"v");
 [d setObject:@"stored" forKey:@"r"]; SHOW(s, @"r"); SHOW(e, @"r");
 [d removeVolatileDomainForName:NSRegistrationDomain]; SHOW(s, @"r"); SHOW(e, @"r2");
 [d removeObjectForKey:@"r"]; SHOW(d, @"r");
 W *w = [W new]; [d addObserver:w forKeyPath:@"r" options:11 context:"one"]; [d setObject:@"new" forKey:@"r"]; [d removeObserver:w forKeyPath:@"r"]; [d addObserver:w forKeyPath:@"r" options:3 context:"plain"]; [d addObserver:w forKeyPath:@"r" options:11 context:"two"]; printf("again\n"); [d setObject:@"newer" forKey:@"r"]; [d removeObserver:w forKeyPath:@"r"]; [d removeObserver:w forKeyPath:@"r"]; [d removeObjectForKey:@"r"];
 [d setObject:@"in the app" forKey:@"g"]; SHOW(s, @"g"); SHOW(e, @"g"); [d removeObjectForKey:@"g"]; [s setObject:@"in the suite" forKey:@"g"]; SHOW(d, @"g"); [s removeObjectForKey:@"g"];
 @try { NSUserDefaults *own = [[NSUserDefaults alloc] initWithSuiteName:NSGlobalDomain]; printf("global %s\n", own ? "made" : "nil"); } @catch (id x) { printf("raises %s\n", [x description].UTF8String); } } }

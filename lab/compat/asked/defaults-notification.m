// Asked by the cloud lab, 24 December 2026: when does NSUserDefaultsDidChangeNotification come? The documentation says "on the same thread you used to make the
// change", and leaves open whether before the call returns, whether for a value that is there already, and in which order with the key's observers.
// Build: clang -framework Foundation defaults-notification.m -o defaults-notification (no ARC); run: ./defaults-notification > defaults-notification.macos
#import <Foundation/Foundation.h>
#include <stdio.h>

static const char *now = "?";
@interface Watch : NSObject
@end
@implementation Watch
- (void)changed:(NSNotification *)n { printf("notification while %s, %s thread\n", now, [NSThread isMainThread] ? "main" : "another"); }
- (void)observeValueForKeyPath:(NSString *)k ofObject:(id)o change:(NSDictionary *)c context:(void *)x { printf("key observer while %s, %s thread\n", now, [NSThread isMainThread] ? "main" : "another"); }
@end

static void step(const char *name, void (^work)(void)) {
	printf("== %s\n", name);
	now = "the call runs";
	work();
	now = "the run loop runs afterwards";
	[[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.5]];
}

int main(void) {
	NSAutoreleasePool *pool = [NSAutoreleasePool new];
	setvbuf(stdout, NULL, _IONBF, 0);
	NSUserDefaults *d = [NSUserDefaults standardUserDefaults];
	[d removeObjectForKey:@"asked-a"];
	[d registerDefaults:@{ @"asked-b" : @"registered" }];
	[[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.5]];
	Watch *w = [Watch new];
	[[NSNotificationCenter defaultCenter] addObserver:w selector:@selector(changed:) name:NSUserDefaultsDidChangeNotification object:nil];
	[d addObserver:w forKeyPath:@"asked-a" options:0 context:NULL];
	step("a new value", ^{ [d setObject:@"one" forKey:@"asked-a"]; });
	step("the same value again", ^{ [d setObject:@"one" forKey:@"asked-a"]; });
	step("another value", ^{ [d setObject:@"two" forKey:@"asked-a"]; });
	step("three changes in a row", ^{ for (int i = 0; i < 3; i++) [d setInteger:i forKey:@"asked-a"]; });
	step("removed", ^{ [d removeObjectForKey:@"asked-a"]; });
	step("removed though it isn't there", ^{ [d removeObjectForKey:@"asked-a"]; });
	step("the registered value", ^{ [d setObject:@"registered" forKey:@"asked-b"]; });
	step("registerDefaults:", ^{ [d registerDefaults:@{ @"asked-c" : @1 }]; });
	step("from another thread", ^{ dispatch_sync(dispatch_get_global_queue(0, 0), ^{ [d setObject:@"three" forKey:@"asked-a"]; }); dispatch_semaphore_t s = dispatch_semaphore_create(0); [NSThread detachNewThreadWithBlock:^{ [d setObject:@"four" forKey:@"asked-a"]; dispatch_semaphore_signal(s); }]; dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); });
	step("setPersistentDomain:forName:", ^{ [d setPersistentDomain:@{ @"asked-a" : @"five" } forName:[[NSProcessInfo processInfo] processName]]; });
	[d removeObserver:w forKeyPath:@"asked-a"];
	[d removeObjectForKey:@"asked-a"];
	[d removeObjectForKey:@"asked-b"];
	[pool release];
	return 0;
}

#import <Foundation/Foundation.h>
static void say(const char *what, void (^b)(void)) { @try { b(); printf("%s: fine\n", what); } @catch (NSException *e) { printf("%s: %s: %s\n", what, e.name.UTF8String, e.reason.UTF8String); } fflush(stdout); }
int main(void) { @autoreleasepool {
  NSTask *t = [NSTask new]; say("waitUntilExit, never launched", ^{ [t waitUntilExit]; }); say("terminationStatus, never launched", ^{ printf("%d\n", [t terminationStatus]); });
  say("isRunning", ^{ printf("%d\n", [t isRunning]); }); say("processIdentifier", ^{ printf("%d\n", [t processIdentifier]); });
  say("launch without a path", ^{ [t launch]; });
  NSTask *u = [NSTask new]; u.executableURL = [NSURL fileURLWithPath:@"/no/such/program"];
  say("launchAndReturnError:, no such program", ^{ NSError *e = nil; BOOL ok = [u launchAndReturnError:&e]; printf("%d %s %ld %s | %s\n", ok, e.domain.UTF8String, (long)e.code, e.localizedDescription.UTF8String, [[[e.userInfo allKeys] sortedArrayUsingSelector:@selector(compare:)] componentsJoinedByString:@","].UTF8String); });
  say("then waitUntilExit", ^{ [u waitUntilExit]; }); say("then terminationStatus", ^{ printf("%d\n", [u terminationStatus]); }); say("then launch", ^{ [u launch]; });
  NSTask *v = [NSTask new]; v.launchPath = @"/usr/bin/true"; say("launch", ^{ [v launch]; [v waitUntilExit]; printf("%d %ld %d\n", v.terminationStatus, (long)v.terminationReason, v.isRunning); }); say("launch again", ^{ [v launch]; }); say("setArguments: after it", ^{ v.arguments = @[@"a"]; }); say("terminate after it", ^{ [v terminate]; });
  NSTask *w = [NSTask new]; w.launchPath = @"/bin/sleep"; w.arguments = @[@"5"]; say("sleep", ^{ [w launch]; }); say("status while it runs", ^{ printf("%d\n", [w terminationStatus]); }); say("terminate", ^{ [w terminate]; [w waitUntilExit]; printf("%d %ld\n", w.terminationStatus, (long)w.terminationReason); });
  say("terminationReason, never launched", ^{ printf("%ld\n", (long)[t terminationReason]); });
  NSTask *x = [NSTask new]; printf("qos %ld in %d out %d err %d handler %d path %s url %s\n", (long)x.qualityOfService, x.standardInput != nil, x.standardOutput != nil, x.standardError != nil, x.terminationHandler != nil, x.launchPath.UTF8String, x.executableURL.description.UTF8String);
  say("nil arguments", ^{ x.arguments = nil; }); say("nil launchPath", ^{ x.launchPath = nil; }); say("nil environment", ^{ x.environment = nil; }); say("nil directory", ^{ x.currentDirectoryPath = nil; }); say("nil output", ^{ x.standardOutput = nil; });
  NSTask *y = [NSTask new]; y.launchPath = @"/bin/ls"; y.arguments = @[@"/no/such"]; y.standardError = [NSPipe pipe]; y.currentDirectoryURL = [NSURL fileURLWithPath:@"/no/such/folder"];
  say("a folder that isn't there", ^{ NSError *e = nil; BOOL ok = [y launchAndReturnError:&e]; printf("%d %s %ld %s\n", ok, e.domain.UTF8String, (long)e.code, e.localizedDescription.UTF8String); });
  NSTask *z = [NSTask new]; z.launchPath = @"/usr/bin/false"; __block int told = 0, handled = 0; [[NSNotificationCenter defaultCenter] addObserverForName:NSTaskDidTerminateNotification object:z queue:nil usingBlock:^(NSNotification *n) { told = [NSThread isMainThread] ? 1 : 2; }];
  [z launch]; for (int i = 0; i < 20 && !told; i++) [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]]; printf("the notification comes in the %s thread; status %d reason %ld\n", told == 1 ? "first" : told ? "a different" : "no", z.terminationStatus, (long)z.terminationReason);
  NSTask *h = [NSTask new]; h.launchPath = @"/usr/bin/false"; told = 0; [[NSNotificationCenter defaultCenter] addObserverForName:NSTaskDidTerminateNotification object:h queue:nil usingBlock:^(NSNotification *n) { told = [NSThread isMainThread] ? 1 : 2; }];
  h.terminationHandler = ^(NSTask *t) { handled = [NSThread isMainThread] ? 1 : 2; }; [h launch]; for (int i = 0; i < 10; i++) [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]]; printf("with a handler: notification %d handler %d, handler afterwards %d\n", told, handled, h.terminationHandler != nil);
  printf("its folder is %s | %s | %s\n", [[NSTask new].currentDirectoryPath isEqual:[NSFileManager defaultManager].currentDirectoryPath] ? "ours" : "another", [NSTask new].environment.description.UTF8String, [NSTask new].arguments.description.UTF8String);
} return 0; }

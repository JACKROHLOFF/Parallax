// foundation_lifetimes.m: what the "soak" repairs promise, and what they could break: nothing is let go twice, a descriptor is closed exactly once and never too early, a thread that has ended isn't mistaken for a new one, calls to a thread come in order.
//   clang -o t foundation_lifetimes.m -framework Foundation && ./t
#include "check.h"
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include <errno.h>
static int openOnes(void) { int n = 0; for (int i = 0; i < 1024; i++) if (fcntl(i, F_GETFD) != -1) n++; return n; }
@interface Tracked : NSObject @end static int alive; @implementation Tracked - (id) init { alive++; return [super init]; } - (void) dealloc { alive--; [super dealloc]; } @end
@interface Lister : NSObject { @public NSMutableArray *got; int wrong; NSThread *expected; } @end
@implementation Lister
- (void) take: (NSNumber *) n { [got addObject: n]; }
- (void) whoAmI: (id) x { if ([NSThread currentThread] != expected) wrong++; }
- (void) quick: (id) x { }
- (void) live: (id) x { @autoreleasepool { [[NSRunLoop currentRunLoop] addPort: [NSMachPort port] forMode: NSDefaultRunLoopMode]; [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 1.5]]; } }
- (void) size: (id) x { [got addObject: @(pthread_get_stacksize_np(pthread_self()))]; }
@end
int main(void) {
  @autoreleasepool {
    // exceptions: the text lives as long as the exception, no longer
    for (int i = 0; i < 300; i++) @autoreleasepool { @try { [NSException raise: @"Mine" format: @"number %d of %@", i, @"many"]; } @catch (NSException *e) { if (![[e reason] isEqual: [NSString stringWithFormat: @"number %d of many", i]]) expect(0, "reason kept", "%s", [[e reason] UTF8String]); } }
    NSException *late = nil; @autoreleasepool { @try { [NSException raise: @"Mine" format: @"kept %d", 7]; } @catch (NSException *e) { late = [e retain]; } } expect([[late reason] isEqual: @"kept 7"], "the text outlives the pool", "%s", [[late reason] UTF8String]);

    // JSON: every shape, read twice in pools, so that one release too many shows
    NSArray *texts = @[@"{}", @"[]", @"{\"a\":1}", @"{\"a\":1,\"a\":2}", @"[1,2.5,-3e2,true,false,null,\"x\\u00e9\\n\",{\"b\":[{}]}]", @"\"alone\"", @"12", @"null", @"true"]; NSMutableString *big = [NSMutableString stringWithString: @"{"]; for (int i = 0; i < 500; i++) [big appendFormat: @"%@\"key%d\":[%d,\"v%d\"]", i ? @"," : @"", i, i, i]; [big appendString: @"}"];
    for (NSString *t in [texts arrayByAddingObject: big]) for (NSUInteger o = 0; o < 8; o++) { NSData *d = [t dataUsingEncoding: NSUTF8StringEncoding]; id kept = nil; NSString *before = nil; for (int k = 0; k < 40; k++) @autoreleasepool { id v = [NSJSONSerialization JSONObjectWithData: d options: o error: NULL]; if (k == 20) { kept = [v retain]; before = [[v description] copy]; } } if (kept && ![[kept description] isEqual: before]) expect(0, "JSON value lives on", "%s", [t UTF8String]); [kept release]; }
    NSArray *broken = @[@"{\"a\":1", @"{\"a\":1 \"b\"", @"{\"a\"", @"[1,2", @"{\"a\":{\"b\":[1,{\"c\":x}]}}", @"", @"{,}"]; for (NSString *t in broken) for (int k = 0; k < 200; k++) @autoreleasepool { NSError *e = nil; id v = [NSJSONSerialization JSONObjectWithData: [t dataUsingEncoding: NSUTF8StringEncoding] options: 0 error: &e]; if (v || (!e && [t length])) { expect(0, "broken JSON is refused", "%s", [t UTF8String]); break; } }
    expect(1, "JSON read thousands of times", "");

    // descriptors: closed once, and not somebody else's
    NSString *path = [scratch() stringByAppendingPathComponent: @"f"]; [@"hello" writeToFile: path atomically: NO encoding: NSUTF8StringEncoding error: NULL]; @autoreleasepool { [[NSFileHandle fileHandleForReadingAtPath: path] readDataToEndOfFile]; } int before = openOnes();
    for (int i = 0; i < 50; i++) @autoreleasepool { [[NSFileHandle fileHandleForReadingAtPath: path] readDataToEndOfFile]; [NSFileHandle fileHandleForWritingAtPath: path]; [NSFileHandle fileHandleForUpdatingAtPath: path]; [NSFileHandle fileHandleForReadingAtPath: @"/no/such"]; }
    expect(openOnes() == before, "handles made from a path close their file", "%d more open", openOnes() - before);
    @autoreleasepool { NSFileHandle *h = [NSFileHandle fileHandleForReadingAtPath: path]; int fd = [h fileDescriptor]; [h closeFile]; int other = open("/dev/null", O_RDONLY); expect(other == fd, "closed at once", "%d and %d", other, fd); } expect(fcntl(openOnes() ? 0 : 0, F_GETFD) != -1, "stdin is still there", "closed");
    int nul = open("/dev/null", O_RDONLY), kept = -1; @autoreleasepool { NSFileHandle *h = [[NSFileHandle alloc] initWithFileDescriptor: nul]; [h release]; kept = fcntl(nul, F_GETFD); } expect(kept != -1, "a descriptor that was handed in stays open", "closed"); close(nul);
    { int a = -1; @autoreleasepool { NSFileHandle *h = [NSFileHandle fileHandleForReadingAtPath: path]; a = [h fileDescriptor]; [h closeFile]; a = open("/dev/null", O_RDONLY); } expect(fcntl(a, F_GETFD) != -1, "letting go of a closed handle leaves the number's next owner alone", "closed"); close(a); }

    // pipes
    before = openOnes(); for (int i = 0; i < 50; i++) @autoreleasepool { NSPipe *p = [NSPipe pipe]; [[p fileHandleForWriting] writeData: [NSData dataWithBytes: "x" length: 1]]; [[p fileHandleForWriting] closeFile]; if ([[[p fileHandleForReading] readDataToEndOfFile] length] != 1) expect(0, "a pipe carries", ""); } expect(openOnes() == before, "pipes close both ends", "%d more open", openOnes() - before);
    NSFileHandle *end; int before2 = openOnes(); (void)before2; @autoreleasepool { NSPipe *p = [NSPipe pipe]; end = [[p fileHandleForReading] retain]; [[p fileHandleForWriting] writeData: [NSData dataWithBytes: "yz" length: 2]]; [[p fileHandleForWriting] closeFile]; } expect([[end readDataToEndOfFile] length] == 2, "an end that was kept outlives its pipe", "nothing to read"); [end release];

    // threads
    Lister *l = [Lister new]; l->got = [NSMutableArray new]; for (int k = 0; k < 3; k++) { NSThread *t = [[NSThread alloc] initWithTarget: l selector: @selector(size:) object: nil]; if (k) [t setStackSize: k == 1 ? 4 << 20 : 1 << 20]; [t start]; waitFor(5, ^BOOL { return [t isFinished]; }); [t release]; }
    expect([[l->got objectAtIndex: 1] intValue] >= 4 << 20 && [[l->got objectAtIndex: 2] intValue] >= 1 << 20, "the stack has the size that was asked for", "%s", [[l->got componentsJoinedByString: @" "] UTF8String]); [l->got removeAllObjects];
    alive = 0; for (int i = 0; i < 200; i++) @autoreleasepool { Tracked *o = [Tracked new]; NSThread *t = [[NSThread alloc] initWithTarget: l selector: @selector(quick:) object: o]; [t start]; while (![t isFinished]) usleep(50); [t release]; [o release]; } waitFor(1, ^BOOL { return alive == 0; }); expect(alive == 0, "an ended thread lets its object go", "%d of 200 kept", alive);
    // order
    for (int i = 0; i < 500; i++) [l performSelectorOnMainThread: @selector(take:) withObject: @(i) waitUntilDone: NO]; waitFor(5, ^BOOL { return [l->got count] == 500; }); int out = 0; for (NSUInteger i = 0; i < [l->got count]; i++) if ([[l->got objectAtIndex: i] intValue] != (int)i) out++;
    expect([l->got count] == 500 && out == 0, "500 calls to the main thread in order", "%lu came, %d out of place", (unsigned long)[l->got count], out);
    [l->got removeAllObjects]; [[NSRunLoop currentRunLoop] performBlock: ^{ [l take: @(-1)]; }]; [l performSelectorOnMainThread: @selector(take:) withObject: @1 waitUntilDone: NO modes: @[@"other"]]; [l performSelectorOnMainThread: @selector(take:) withObject: @2 waitUntilDone: NO]; waitFor(1, ^BOOL { return [l->got count] >= 2; });
    expect([l->got containsObject: @2] && ![l->got containsObject: @1], "only in its own mode", "%s", [[l->got componentsJoinedByString: @" "] UTF8String]);
    [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
  }
  return finish();
}

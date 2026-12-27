// thread_ended_calls.m: performSelector:onThread: with a thread that has ended must never run on another thread, though the new one may lie at the same place in memory.
//   clang -o t thread_ended_calls.m -framework Foundation && ./t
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
- (void) nap: (id) x { usleep(200000); }
- (void) live: (id) x { @autoreleasepool { [[NSRunLoop currentRunLoop] addPort: [NSMachPort port] forMode: NSDefaultRunLoopMode]; [[NSRunLoop currentRunLoop] runUntilDate: [NSDate dateWithTimeIntervalSinceNow: 1.5]]; } }
- (void) size: (id) x { [got addObject: @(pthread_get_stacksize_np(pthread_self()))]; }
@end
int main(void) {
  @autoreleasepool {
    Lister *l = [Lister new]; l->got = [NSMutableArray new]; int misled = 0, same = 0, refused = 0;
    for (int i = 0; i < 6; i++) @autoreleasepool {
      NSThread *dead = [[NSThread alloc] initWithTarget: l selector: @selector(quick:) object: nil]; [dead start]; while (![dead isFinished]) usleep(50); usleep(20000);
      NSThread *next = [[NSThread alloc] initWithTarget: l selector: @selector(live:) object: nil]; [next start]; l->expected = dead; l->wrong = 0;
      @try { [l performSelector: @selector(whoAmI:) onThread: dead withObject: nil waitUntilDone: NO]; } @catch (NSException *e) { refused++; }
      waitFor(0.4, ^BOOL { return l->wrong > 0; }); misled += l->wrong; (void)same;
    }
    printf("note refused with an exception: %d of 6\n", refused);
    expect(misled == 0, "a call for an ended thread runs on no other", "%d of 6 ran on a new thread", misled);
    // waiting for a thread that has ended, or ends before it comes to it, must end too
    __block int raised = 0, back = 0; __block Lister *m = l;
    [NSThread detachNewThreadWithBlock: ^{ @autoreleasepool { NSThread *dead = [[NSThread alloc] initWithTarget: m selector: @selector(quick:) object: nil]; [dead start]; while (![dead isFinished]) usleep(50); usleep(20000); @try { [m performSelector: @selector(quick:) onThread: dead withObject: nil waitUntilDone: YES]; } @catch (NSException *e) { raised++; } back++; } }];
    expect(waitFor(3, ^BOOL { return back == 1; }), "waiting for an ended thread ends", "still waiting after 3 s"); expect(raised == 1, "with an exception", "%d", raised);
    [NSThread detachNewThreadWithBlock: ^{ @autoreleasepool { NSThread *busy = [[NSThread alloc] initWithTarget: m selector: @selector(nap:) object: nil]; [busy start]; usleep(20000); @try { [m performSelector: @selector(quick:) onThread: busy withObject: nil waitUntilDone: YES]; } @catch (NSException *e) { raised++; } back++; } }];
    expect(waitFor(3, ^BOOL { return back == 2; }), "waiting for a thread that ends meanwhile ends", "still waiting after 3 s"); expect(raised == 2, "with an exception too", "%d", raised);
  }
  return finish();
}

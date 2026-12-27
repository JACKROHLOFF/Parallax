// The price of the operations every Mac app is made of, in nanoseconds each: messages, objects, text, collections, threads, files.
// Built and run like Darling's own tests (mactest.sh), and on a Mac with: clang -O2 -fno-objc-arc basics.m -framework Foundation.
// Each line: name, best of five rounds. Rounds are as long as they need to be to take about 20 ms.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#include <fcntl.h>
#include <mach/mach_time.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>

extern id objc_loadWeakRetained(id *);  // public in the runtime's ABI (clang's ARC documentation)
@interface Plain : NSObject { @public NSInteger number; NSString *name; } @property(nonatomic) NSInteger number; @property(nonatomic, copy) NSString *name; - (void)nothing; @end
@implementation Plain
@synthesize number, name;
- (void)nothing {}
- (void)dealloc { [name release]; [super dealloc]; }
@end
@interface Watcher : NSObject { @public long seen; } @end
@implementation Watcher
- (void)observeValueForKeyPath:(NSString *)k ofObject:(id)o change:(NSDictionary *)c context:(void *)x { seen++; }
- (void)heard:(NSNotification *)n { seen++; }
@end

static double now(void) { static mach_timebase_info_data_t t; if (!t.denom) mach_timebase_info(&t); return (double)mach_absolute_time() * t.numer / t.denom; }
static void measure(const char *name, void (^work)(long)) {
  const char *only = getenv("ONLY"); if (only && !strstr(name, only)) return;
  long n = 1; double took = 0;
  for (;;) { @autoreleasepool { double a = now(); work(n); took = now() - a; } if (took > 5e6 || n > 1L << 40) break; n *= took < 5e4 ? 50 : 4; }
  n = (long)(n * 2e7 / took) + 1; double best = 1e300;
  for (int i = 0; i < 5; i++) @autoreleasepool { double a = now(); work(n); double each = (now() - a) / n; if (each < best) best = each; }
  printf("%-28s %12.1f\n", name, best); fflush(stdout);
}
static void *idle(void *x) { return x; }
static volatile long sink;

int main(void) { @autoreleasepool {
  Plain *p = [[Plain alloc] init]; NSObject *o = [[NSObject alloc] init]; Watcher *w = [[Watcher alloc] init]; Class plain = [Plain class];
  measure("message", ^(long n) { while (n--) [p nothing]; });
  measure("retain and release", ^(long n) { while (n--) { [p retain]; [p release]; } });
  measure("object made and freed", ^(long n) { while (n--) [[[Plain alloc] init] release]; });
  measure("autoreleased object", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) [[[Plain alloc] init] autorelease]; } });
  measure("is a kind of class", ^(long n) { while (n--) sink += [p isKindOfClass:[NSString class]]; });
  measure("responds to selector", ^(long n) { while (n--) sink += [p respondsToSelector:@selector(count)]; });
  measure("weak reference", ^(long n) { id weak = nil; objc_storeWeak(&weak, o); while (n--) { id s = objc_loadWeakRetained(&weak); [s release]; } objc_storeWeak(&weak, nil); });
  measure("synchronized", ^(long n) { while (n--) @synchronized(p) { sink++; } });
  measure("associated object", ^(long n) { static char key; while (n--) { objc_setAssociatedObject(o, &key, p, OBJC_ASSOCIATION_RETAIN_NONATOMIC); sink += objc_getAssociatedObject(o, &key) != nil; } });
  measure("exception", ^(long n) { while (n--) @try { @throw p; } @catch (id e) { sink++; } });
  measure("class by name", ^(long n) { while (n--) sink += NSClassFromString(@"NSMutableArray") != Nil; });
  measure("invocation", ^(long n) { NSInvocation *i = [NSInvocation invocationWithMethodSignature:[p methodSignatureForSelector:@selector(nothing)]]; [i setSelector:@selector(nothing)]; [i setTarget:p]; while (n--) [i invoke]; });
  measure("text from a format", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [[NSString stringWithFormat:@"%d of %@", i, @"many"] length]; } });
  NSString *text = @"The quick brown fox jumps over the lazy dog";
  measure("text searched", ^(long n) { while (n--) sink += [text rangeOfString:@"lazy"].location; });
  measure("text compared", ^(long n) { while (n--) sink += [text isEqualToString:@"The quick brown fox jumps over the lazy cat"]; });
  measure("character of a text", ^(long n) { while (n--) sink += [text characterAtIndex:n % 40]; });
  measure("text split", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 20; i++, n--) sink += [[text componentsSeparatedByString:@" "] count]; } });
  measure("localized compare", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [text localizedStandardCompare:@"the quick brown fax"]; } });
  measure("number object", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [[NSNumber numberWithDouble:i * 0.37] intValue]; } });
  measure("array filled, per item", ^(long n) { NSMutableArray *a = [NSMutableArray array]; while (n--) [a addObject:p]; });
  NSMutableArray *hundred = [NSMutableArray array]; for (int i = 0; i < 100; i++) [hundred addObject:[NSNumber numberWithInt:(i * 37) % 100]];
  measure("array walked, per item", ^(long n) { for (; n > 0; n -= 100) for (id x in hundred) sink += x != nil; });
  measure("array of 100 sorted", ^(long n) { while (n--) @autoreleasepool { sink += [[hundred sortedArrayUsingSelector:@selector(compare:)] count]; } });
  NSMutableDictionary *d = [NSMutableDictionary dictionary]; for (int i = 0; i < 1000; i++) [d setObject:p forKey:[NSString stringWithFormat:@"key %d", i]];
  measure("dictionary lookup", ^(long n) { while (n--) sink += [d objectForKey:@"key 500"] != nil; });
  measure("dictionary set", ^(long n) { while (n--) [d setObject:p forKey:@"key 501"]; });
  measure("value for key", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [[p valueForKey:@"number"] intValue]; } });
  [p addObserver:w forKeyPath:@"number" options:NSKeyValueObservingOptionNew context:NULL];
  measure("observed change", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) [p setNumber:n]; } });
  [p removeObserver:w forKeyPath:@"number"];
  NSNotificationCenter *c = [NSNotificationCenter defaultCenter]; [c addObserver:w selector:@selector(heard:) name:@"lab" object:nil];
  measure("notification", ^(long n) { while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) [c postNotificationName:@"lab" object:p]; } });
  measure("memory 32 bytes", ^(long n) { while (n--) { void *volatile m = malloc(32); free(m); } });
  measure("memory 4 KB", ^(long n) { while (n--) { void *volatile m = malloc(4096); free(m); } });
  measure("memory 1 MB, touched", ^(long n) { while (n--) { char *volatile m = malloc(1 << 20); for (int i = 0; i < 1 << 20; i += 4096) m[i] = 1; free(m); } });
  dispatch_queue_t q = dispatch_queue_create("lab", NULL);
  measure("queue, waited for", ^(long n) { while (n--) dispatch_sync(q, ^{ sink++; }); });
  measure("queue, handed over", ^(long n) { while (n-- > 0) dispatch_async(q, ^{ sink++; }); dispatch_sync(q, ^{}); });
  measure("there and back on queues", ^(long n) { dispatch_semaphore_t s = dispatch_semaphore_create(0); while (n--) { dispatch_async(q, ^{ dispatch_semaphore_signal(s); }); dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); } dispatch_release(s); });
  measure("thread", ^(long n) { while (n--) { pthread_t t; pthread_create(&t, NULL, idle, NULL); pthread_join(t, NULL); } });
  pthread_mutex_t *mutex = malloc(sizeof *mutex); pthread_mutex_init(mutex, NULL);
  measure("lock", ^(long n) { while (n--) { pthread_mutex_lock(mutex); sink++; pthread_mutex_unlock(mutex); } });
  measure("system call", ^(long n) { while (n--) sink += getppid(); });
  measure("time of day", ^(long n) { while (n--) sink += (long)CFAbsoluteTimeGetCurrent(); });
  measure("file looked at", ^(long n) { struct stat s; while (n--) sink += stat("/usr/lib/libSystem.B.dylib", &s); });
  measure("file opened", ^(long n) { while (n--) { int f = open("/usr/lib/libSystem.B.dylib", O_RDONLY); char b[512]; sink += read(f, b, sizeof b); close(f); } });
  measure("file exists (Foundation)", ^(long n) { NSFileManager *f = [NSFileManager defaultManager]; while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [f fileExistsAtPath:@"/usr/lib/libSystem.B.dylib"]; } });
  measure("mach port", ^(long n) { while (n--) { mach_port_t m; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &m); mach_port_mod_refs(mach_task_self(), m, MACH_PORT_RIGHT_RECEIVE, -1); } });
  measure("run loop turn", ^(long n) { while (n--) CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0, true); });
  measure("settings read", ^(long n) { NSUserDefaults *u = [NSUserDefaults standardUserDefaults]; while (n > 0) @autoreleasepool { for (int i = 0; i < 100; i++, n--) sink += [u boolForKey:@"nothing here"]; } });
  measure("JSON read, small", ^(long n) { NSData *j = [@"{\"a\":[1,2,3],\"b\":{\"c\":\"text\",\"d\":true}}" dataUsingEncoding:NSUTF8StringEncoding]; while (n--) @autoreleasepool { sink += [[NSJSONSerialization JSONObjectWithData:j options:0 error:NULL] count]; } });
  measure("date written", ^(long n) { NSDateFormatter *f = [[[NSDateFormatter alloc] init] autorelease]; [f setDateFormat:@"yyyy-MM-dd HH:mm:ss"]; NSDate *t = [NSDate dateWithTimeIntervalSince1970:1e9]; while (n--) @autoreleasepool { sink += [[f stringFromDate:t] length]; } });
  puts("FINISHED"); }
  return 0;
}

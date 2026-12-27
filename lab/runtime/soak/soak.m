// What stays behind when a program does the same small thing many times: the faults that only a long session shows. One operation a process (the first
// argument; without one: the list). A tenth of the rounds warms up; then the state is written down, the rest is done, and it is written down again.
//   soak OPERATION ROUNDS   ->  "left NAME VALUE" for each kind: mappings, resident KB, Mach port names, file descriptors, threads; soak.py adds what stayed in darlingserver
// The right answer is about 0 per round for all of them: every operation gives back what it took.
#import <Foundation/Foundation.h>
#include "../say.h"
#include <dirent.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <mach/mach.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <sys/event.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
extern char **environ;
static void *idle(void *x) { return x; }
static void turn_loop(double s) { CFRunLoopRunInMode(kCFRunLoopDefaultMode, s, true); }
typedef void (^op)(void);
static NSDictionary *operations(void) {
  static mach_port_t port; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &port); mach_port_insert_right(mach_task_self(), port, port, MACH_MSG_TYPE_MAKE_SEND);
  return @{
    @"thread": [^{ pthread_t t; pthread_create(&t, NULL, idle, NULL); pthread_join(t, NULL); } copy],
    @"nsthread": [^{ dispatch_semaphore_t s = dispatch_semaphore_create(0); [NSThread detachNewThreadWithBlock:^{ dispatch_semaphore_signal(s); }]; dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); dispatch_release(s); } copy],
    @"port": [^{ mach_port_t p; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p); mach_port_insert_right(mach_task_self(), p, p, MACH_MSG_TYPE_MAKE_SEND); mach_port_deallocate(mach_task_self(), p); mach_port_mod_refs(mach_task_self(), p, MACH_PORT_RIGHT_RECEIVE, -1); } copy],
    @"message": [^{ struct { mach_msg_header_t h; char b[200]; mach_msg_trailer_t t; } g; g.h = (mach_msg_header_t){ MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0), 200, port, 0, 0, 7 }; mach_msg(&g.h, MACH_SEND_MSG, 200, 0, 0, 0, 0); mach_msg(&g.h, MACH_RCV_MSG, 0, sizeof g, port, 0, 0); } copy],
    @"message-memory": [^{ struct { mach_msg_header_t h; mach_msg_body_t b; mach_msg_ool_descriptor_t d; mach_msg_trailer_t t; char room[64]; } g; vm_address_t v = 0; vm_allocate(mach_task_self(), &v, 65536, VM_FLAGS_ANYWHERE); memset((void *)v, 1, 65536);
      g.h = (mach_msg_header_t){ MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0) | MACH_MSGH_BITS_COMPLEX, sizeof g.h + sizeof g.b + sizeof g.d, port, 0, 0, 8 }; g.b.msgh_descriptor_count = 1; g.d = (mach_msg_ool_descriptor_t){ .address = (void *)v, .size = 65536, .deallocate = 1, .copy = MACH_MSG_VIRTUAL_COPY, .type = MACH_MSG_OOL_DESCRIPTOR };
      mach_msg(&g.h, MACH_SEND_MSG, g.h.msgh_size, 0, 0, 0, 0); if (!mach_msg(&g.h, MACH_RCV_MSG, 0, sizeof g, port, 0, 0)) vm_deallocate(mach_task_self(), (vm_address_t)g.d.address, g.d.size); } copy],
    @"semaphore": [^{ semaphore_t s; semaphore_create(mach_task_self(), &s, SYNC_POLICY_FIFO, 0); semaphore_signal(s); semaphore_wait(s); semaphore_destroy(mach_task_self(), s); } copy],
    @"vm": [^{ vm_address_t v = 0; vm_allocate(mach_task_self(), &v, 1 << 20, VM_FLAGS_ANYWHERE); *(char *)v = 1; vm_deallocate(mach_task_self(), v, 1 << 20); } copy],
    @"task-threads": [^{ thread_act_array_t l; mach_msg_type_number_t n; if (!task_threads(mach_task_self(), &l, &n)) { for (unsigned i = 0; i < n; i++) mach_port_deallocate(mach_task_self(), l[i]); vm_deallocate(mach_task_self(), (vm_address_t)l, n * sizeof *l); } } copy],
    @"fork": [^{ pid_t p = fork(); if (!p) _exit(0); waitpid(p, NULL, 0); } copy],
    @"spawn": [^{ char *v[] = { "/usr/bin/true", 0 }; pid_t p; if (!posix_spawn(&p, v[0], NULL, NULL, v, environ)) waitpid(p, NULL, 0); } copy],
    @"nstask": [^{ NSTask *t = [[NSTask alloc] init]; NSPipe *p = [NSPipe pipe]; [t setLaunchPath:@"/bin/echo"]; [t setArguments:@[@"x"]]; [t setStandardOutput:p]; [t launch]; [[p fileHandleForReading] readDataToEndOfFile]; [t waitUntilExit]; [t release]; } copy],
    @"file": [^{ close(open("/usr/lib/libSystem.B.dylib", O_RDONLY)); } copy],
    @"kqueue": [^{ int q = kqueue(); struct kevent e; EV_SET(&e, 1, EVFILT_TIMER, EV_ADD, 0, 1, 0); kevent(q, &e, 1, &e, 1, NULL); close(q); } copy],
    @"kqueue-port": [^{ int q = kqueue(); struct kevent64_s e; EV_SET64(&e, port, EVFILT_MACHPORT, EV_ADD, 0, 0, 0, 0, 0); struct timespec z = { 0, 0 }; kevent64(q, &e, 1, &e, 1, 0, &z); close(q); } copy],
    @"socketpair": [^{ int s[2]; socketpair(AF_UNIX, SOCK_STREAM, 0, s); write(s[0], "x", 1); char c; read(s[1], &c, 1); close(s[0]); close(s[1]); } copy],
    @"queue": [^{ dispatch_queue_t q = dispatch_queue_create("soak", NULL); dispatch_async(q, ^{}); dispatch_sync(q, ^{}); dispatch_release(q); } copy],
    @"timer-source": [^{ dispatch_semaphore_t s = dispatch_semaphore_create(0); dispatch_source_t t = dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER, 0, 0, dispatch_get_global_queue(0, 0)); dispatch_source_set_timer(t, DISPATCH_TIME_NOW, NSEC_PER_SEC, 0); dispatch_source_set_event_handler(t, ^{ dispatch_source_cancel(t); }); dispatch_source_set_cancel_handler(t, ^{ dispatch_semaphore_signal(s); }); dispatch_resume(t); dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); dispatch_release(t); dispatch_release(s); } copy],
    @"file-handle": [^{ [[NSFileHandle fileHandleForReadingAtPath:@"/usr/lib/libSystem.B.dylib"] readDataOfLength:16]; } copy],
    @"pipe": [^{ NSPipe *p = [NSPipe pipe]; [[p fileHandleForWriting] writeData:[NSData dataWithBytes:"x" length:1]]; [[p fileHandleForWriting] closeFile]; [[p fileHandleForReading] readDataToEndOfFile]; } copy],
    @"plist": [^{ id o = @{ @"a": @[ @1, @2.5, @"x" ], @"b": [NSDate date] }; NSData *d = [NSPropertyListSerialization dataWithPropertyList:o format:NSPropertyListBinaryFormat_v1_0 options:0 error:NULL]; [NSPropertyListSerialization propertyListWithData:d options:0 format:NULL error:NULL]; } copy],
    @"json": [^{ [NSJSONSerialization JSONObjectWithData:[NSJSONSerialization dataWithJSONObject:@[ @{ @"k": @"v" } ] options:0 error:NULL] options:0 error:NULL]; } copy],
    @"port-source": [^{ mach_port_t p; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p); dispatch_semaphore_t s = dispatch_semaphore_create(0); dispatch_source_t t = dispatch_source_create(DISPATCH_SOURCE_TYPE_MACH_RECV, p, 0, dispatch_get_global_queue(0, 0)); dispatch_source_set_event_handler(t, ^{}); dispatch_source_set_cancel_handler(t, ^{ mach_port_mod_refs(mach_task_self(), p, MACH_PORT_RIGHT_RECEIVE, -1); dispatch_semaphore_signal(s); }); dispatch_resume(t); dispatch_source_cancel(t); dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); dispatch_release(t); dispatch_release(s); } copy],
    @"nstimer": [^{ __block BOOL done = NO; NSTimer *t = [NSTimer scheduledTimerWithTimeInterval:0.0001 repeats:NO block:^(NSTimer *x) { done = YES; }]; (void)t; for (int i = 0; i < 1000 && !done; i++) turn_loop(0.0005); } copy],
    @"runloop-thread": [^{ dispatch_semaphore_t s = dispatch_semaphore_create(0); [NSThread detachNewThreadWithBlock:^{ NSPort *p = [NSMachPort port]; [[NSRunLoop currentRunLoop] addPort:p forMode:NSDefaultRunLoopMode]; turn_loop(0); [[NSRunLoop currentRunLoop] removePort:p forMode:NSDefaultRunLoopMode]; [p invalidate]; dispatch_semaphore_signal(s); }]; dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); dispatch_release(s); } copy],
    @"operation": [^{ NSOperationQueue *q = [[NSOperationQueue alloc] init]; for (int i = 0; i < 4; i++) [q addOperationWithBlock:^{}]; [q waitUntilAllOperationsAreFinished]; [q release]; } copy],
    @"main-from-thread": [^{ __block BOOL done = NO; dispatch_async(dispatch_get_global_queue(0, 0), ^{ dispatch_async(dispatch_get_main_queue(), ^{ done = YES; }); }); for (int i = 0; i < 100 && !done; i++) turn_loop(0.05); } copy],
    @"dlopen": [^{ void *h = dlopen("/usr/lib/libz.1.dylib", RTLD_NOW | RTLD_LOCAL); if (h) dlclose(h); } copy],
    @"exception": [^{ @try { [@[] objectAtIndex:3]; } @catch (id e) { } } copy],
    @"signal": [^{ signal(SIGUSR2, SIG_IGN); kill(getpid(), SIGUSR2); } copy],
    @"text": [^{ NSMutableString *s = [NSMutableString stringWithFormat:@"%d %@", 5, @"ä"]; [s appendString:[s uppercaseString]]; [s dataUsingEncoding:NSUTF16StringEncoding]; [[NSRegularExpression regularExpressionWithPattern:@"[0-9]+" options:0 error:NULL] numberOfMatchesInString:s options:0 range:NSMakeRange(0, [s length])]; } copy],
    @"file-foundation": [^{ NSString *p = [NSTemporaryDirectory() stringByAppendingPathComponent:@"soak"]; [@"text" writeToFile:p atomically:YES encoding:NSUTF8StringEncoding error:NULL]; [NSString stringWithContentsOfFile:p encoding:NSUTF8StringEncoding error:NULL]; [[NSFileManager defaultManager] contentsOfDirectoryAtPath:@"/usr/lib/system" error:NULL]; [[NSFileManager defaultManager] removeItemAtPath:p error:NULL]; } copy],
    @"notification": [^{ id o = [[NSNotificationCenter defaultCenter] addObserverForName:@"soak" object:nil queue:nil usingBlock:^(NSNotification *n) {}]; [[NSNotificationCenter defaultCenter] postNotificationName:@"soak" object:nil]; [[NSNotificationCenter defaultCenter] removeObserver:o]; } copy],
    @"date-format": [^{ NSDateFormatter *f = [[NSDateFormatter alloc] init]; [f setDateStyle:NSDateFormatterLongStyle]; [f stringFromDate:[NSDate date]]; [f release]; } copy],
    @"nothing": [^{ } copy],
  };
}
static void state(long v[5]) {
  // an event on libdispatch's own kqueue: until one comes, that keeps what was taken off it (4 KB for each Mach port source), which isn't lost
  dispatch_semaphore_t s = dispatch_semaphore_create(0); dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 20 * NSEC_PER_MSEC), dispatch_get_global_queue(0, 0), ^{ dispatch_semaphore_signal(s); }); dispatch_semaphore_wait(s, DISPATCH_TIME_FOREVER); dispatch_release(s); usleep(100000);
  // Darling's programs can read Linux's own /proc: exact, where macOS's counters are what is being tested
  v[0] = v[1] = v[2] = v[3] = v[4] = 0; char line[4096];
  FILE *f = fopen("/proc/self/maps", "r") ?: fopen("/Volumes/SystemRoot/proc/self/maps", "r"); if (f) { while (fgets(line, sizeof line, f)) v[0]++; fclose(f); }
  f = fopen("/proc/self/status", "r") ?: fopen("/Volumes/SystemRoot/proc/self/status", "r"); if (f) { while (fgets(line, sizeof line, f)) { sscanf(line, "Threads: %ld", &v[4]); } fclose(f); }
  f = fopen("/proc/self/smaps_rollup", "r") ?: fopen("/Volumes/SystemRoot/proc/self/smaps_rollup", "r"); if (f) { while (fgets(line, sizeof line, f)) sscanf(line, "Anonymous: %ld", &v[1]); fclose(f); }
  mach_port_name_array_t names; mach_port_type_array_t types; mach_msg_type_number_t n = 0, k = 0;
  if (!mach_port_names(mach_task_self(), &names, &n, &types, &k)) { vm_deallocate(mach_task_self(), (vm_address_t)names, n * sizeof *names); vm_deallocate(mach_task_self(), (vm_address_t)types, k * sizeof *types); } v[2] = n;
  for (int i = 0; i < 65536; i++) v[3] += fcntl(i, F_GETFD) >= 0;
}
int main(int argc, char **argv) { @autoreleasepool {
  NSDictionary *all = operations(); if (argc < 2) { for (NSString *k in [[all allKeys] sortedArrayUsingSelector:@selector(compare:)]) puts([k UTF8String]); return 0; }
  op work = [all objectForKey:[NSString stringWithUTF8String:argv[1]]]; long rounds = argc > 2 ? atol(argv[2]) : 1000, before[5], after[5]; if (!work) { bad("soak", "no operation %s", argv[1]); return 1; }
  double most = budget(12); state(before); for (long i = 0; i < rounds / 10 + 5; i++) @autoreleasepool { work(); }
  usleep(300000); state(before); state(before); puts("BEFORE"); fflush(stdout); getchar();  // soak.py looks at the server now
  double begin = seconds(); long i = 0; for (; i < rounds && seconds() - begin < most; i++) @autoreleasepool { work(); }
  double took = seconds() - begin; usleep(700000); state(after);
  static const char *kind[] = { "mappings", "resident-KB", "port-names", "descriptors", "threads" };
  note("rounds", "%ld", i); note("microseconds-each", "%.1f", took * 1e6 / i); for (int j = 0; j < 5; j++) note("left", "%s %ld", kind[j], after[j] - before[j]);
  puts("AFTER"); fflush(stdout); getchar(); END(); return 0; } }

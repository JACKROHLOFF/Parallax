// build: -framework CoreFoundation
// The price of the things that cross from a program into the system, in nanoseconds each. The same file is built twice: as a Mac program for Darling
// and as an ordinary Linux program (cc -O1 -pthread boundary.c), and speed.py puts the two beside each other. Linux on the same computer at the same
// time is the floor under Darling: what is above it is Darling's own work, and no Mac is needed to see it. What only a Mac has stands without a floor.
// ../../compat/speed/basics.m is the same for what lies above the system: messages, objects, text.
// Each line: name, then the best of three rounds of about 20 ms.   ONLY=text: only the names that contain it
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach/mach.h>
#include <sys/event.h>
#include <dispatch/dispatch.h>
#include <CoreFoundation/CoreFoundation.h>
#endif
extern char **environ;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
static volatile long sink; static int a[2], b[2]; static char file[256]; static const char *trueprog;
static void measure(const char *name, void (*work)(long)) {
  const char *only = getenv("ONLY"); if (only && !strstr(name, only)) return;
  long n = 1; double took; for (;;) { double t = now(); work(n); took = now() - t; if (took > 5e6 || n > 1L << 30) break; n *= took < 5e5 ? 8 : 3; }
  n = (long)(n * 2e7 / took) + 1; double best = 1e300; for (int i = 0; i < 3; i++) { double t = now(); work(n); double each = (now() - t) / n; if (each < best) best = each; }
  printf("%-32s %.1f\n", name, best); fflush(stdout);
}
static void f_getppid(long n) { while (n--) sink += getppid(); }
static void f_clock(long n) { struct timeval t; while (n--) gettimeofday(&t, 0); }
static void f_stat(long n) { struct stat s; while (n--) sink += stat(file, &s); }
static void f_missing(long n) { struct stat s; while (n--) sink += stat("/tmp/there/is/nothing/here", &s); }
static void f_open(long n) { while (n--) close(open(file, O_RDONLY)); }
static void f_create(long n) { char p[300]; snprintf(p, sizeof p, "%s.new", file); while (n--) { close(open(p, O_CREAT | O_RDWR | O_TRUNC, 0600)); unlink(p); } }
static void f_pread(long n) { char c[4096]; int f = open(file, O_RDONLY); while (n--) sink += pread(f, c, sizeof c, 0); close(f); }
static void f_pipe(long n) { char c = 1; while (n--) { write(a[1], &c, 1); read(a[0], &c, 1); } }
static void *echo(void *x) { char c; while (read(a[0], &c, 1) == 1 && c) write(b[1], &c, 1); return x; }
static void f_pingpong(long n) { pthread_t t; pthread_create(&t, 0, echo, 0); char c = 1; while (n--) { write(a[1], &c, 1); read(b[0], &c, 1); } c = 0; write(a[1], &c, 1); pthread_join(t, 0); }
static void f_mmap(long n) { while (n--) { char *p = mmap(0, 65536, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0); p[0] = 1; munmap(p, 65536); } }
static void f_mprotect(long n) { char *p = mmap(0, 65536, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0); while (n--) { mprotect(p, 65536, PROT_READ); mprotect(p, 65536, PROT_READ | PROT_WRITE); } munmap(p, 65536); }
static void *idle(void *x) { return x; }
static void f_thread(long n) { while (n--) { pthread_t t; pthread_create(&t, 0, idle, 0); pthread_join(t, 0); } }
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t c = PTHREAD_COND_INITIALIZER; static int turn; static long left;
static void *other(void *x) { pthread_mutex_lock(&m); for (;;) { while (turn != 1) pthread_cond_wait(&c, &m); turn = 0; pthread_cond_broadcast(&c); if (left < 0) break; } pthread_mutex_unlock(&m); return x; }
static void f_cond(long n) { pthread_t t; left = turn = 0; pthread_create(&t, 0, other, 0); pthread_mutex_lock(&m); while (n--) { if (!n) left = -1; turn = 1; pthread_cond_broadcast(&c); while (turn) pthread_cond_wait(&c, &m); } pthread_mutex_unlock(&m); pthread_join(t, 0); }
static long shared; static long each;
static void *fight(void *x) { for (long i = 0; i < each; i++) { pthread_mutex_lock(&m); shared++; pthread_mutex_unlock(&m); } return x; }
static void f_contend(long n) { pthread_t t[4]; each = n / 4 + 1; for (int i = 0; i < 4; i++) pthread_create(t + i, 0, fight, 0); for (int i = 0; i < 4; i++) pthread_join(t[i], 0); }
static void heard(int s) { sink++; }
static void f_signal(long n) { signal(SIGUSR1, heard); while (n--) raise(SIGUSR1); }
static void f_fork(long n) { while (n--) { pid_t p = fork(); if (!p) _exit(0); waitpid(p, 0, 0); } }
static void f_spawn(long n) { char *v[] = { (char *)trueprog, 0 }; while (n--) { pid_t p; if (!posix_spawn(&p, trueprog, 0, 0, v, environ)) waitpid(p, 0, 0); } }
static void f_sleep(long n) { struct timespec t = { 0, 1000000 }; while (n--) nanosleep(&t, 0); }
#ifdef __APPLE__
static mach_port_t port; struct msg { mach_msg_header_t h; char b[64]; mach_msg_trailer_t t; };
static void f_port(long n) { while (n--) { mach_port_t p; mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &p); mach_port_mod_refs(mach_task_self(), p, MACH_PORT_RIGHT_RECEIVE, -1); } }
static void f_msg(long n) { struct msg g; while (n--) { g.h = (mach_msg_header_t){ MACH_MSGH_BITS(MACH_MSG_TYPE_MAKE_SEND, 0), sizeof g - sizeof g.t, port, 0, 0, 1 }; mach_msg(&g.h, MACH_SEND_MSG, g.h.msgh_size, 0, 0, 0, 0); mach_msg(&g.h, MACH_RCV_MSG, 0, sizeof g, port, 0, 0); } }
static mach_port_t there, back; static void *answer(void *x) { struct msg g; do { mach_msg(&g.h, MACH_RCV_MSG, 0, sizeof g, there, 0, 0); int id = g.h.msgh_id; g.h = (mach_msg_header_t){ MACH_MSGH_BITS(MACH_MSG_TYPE_MAKE_SEND, 0), sizeof g - sizeof g.t, back, 0, 0, id }; mach_msg(&g.h, MACH_SEND_MSG, g.h.msgh_size, 0, 0, 0, 0); if (!id) return x; } while (1); }
static void f_msgpp(long n) { pthread_t t; pthread_create(&t, 0, answer, 0); struct msg g; while (n--) { g.h = (mach_msg_header_t){ MACH_MSGH_BITS(MACH_MSG_TYPE_MAKE_SEND, 0), sizeof g - sizeof g.t, there, 0, 0, n != 0 }; mach_msg(&g.h, MACH_SEND_MSG, g.h.msgh_size, 0, 0, 0, 0); mach_msg(&g.h, MACH_RCV_MSG, 0, sizeof g, back, 0, 0); } pthread_join(t, 0); }
static void f_vm(long n) { while (n--) { vm_address_t v = 0; vm_allocate(mach_task_self(), &v, 65536, VM_FLAGS_ANYWHERE); *(char *)v = 1; vm_deallocate(mach_task_self(), v, 65536); } }
static void f_region(long n) { while (n--) { mach_vm_address_t v = (mach_vm_address_t)&sink; mach_vm_size_t s; vm_region_basic_info_data_64_t i; mach_msg_type_number_t k = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t o = 0; extern kern_return_t mach_vm_region(vm_map_t, mach_vm_address_t *, mach_vm_size_t *, vm_region_flavor_t, vm_region_info_t, mach_msg_type_number_t *, mach_port_t *); mach_vm_region(mach_task_self(), &v, &s, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&i, &k, &o); } }
static void f_sem(long n) { semaphore_t s; semaphore_create(mach_task_self(), &s, SYNC_POLICY_FIFO, 0); while (n--) { semaphore_signal(s); semaphore_wait(s); } semaphore_destroy(mach_task_self(), s); }
static void f_info(long n) { while (n--) { mach_task_basic_info_data_t i; mach_msg_type_number_t k = MACH_TASK_BASIC_INFO_COUNT; task_info(mach_task_self(), MACH_TASK_BASIC_INFO, (task_info_t)&i, &k); } }
static void f_kqueue(long n) { int q = kqueue(); struct kevent e; EV_SET(&e, 1, EVFILT_USER, EV_ADD | EV_CLEAR, 0, 0, 0); kevent(q, &e, 1, 0, 0, 0); while (n--) { EV_SET(&e, 1, EVFILT_USER, 0, NOTE_TRIGGER, 0, 0); kevent(q, &e, 1, 0, 0, 0); kevent(q, 0, 0, &e, 1, 0); } close(q); }
static void nothing(void *x) {}
static void f_loop(long n) { while (n--) CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0, 1); }
static void f_loopwake(long n) { dispatch_queue_t q = dispatch_get_global_queue(0, 0); (void)q; while (n--) { CFRunLoopPerformBlock(CFRunLoopGetCurrent(), kCFRunLoopDefaultMode, ^{ sink++; }); CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0, 1); } }
static void f_global(long n) { dispatch_group_t g = dispatch_group_create(); while (n--) { dispatch_group_async_f(g, dispatch_get_global_queue(0, 0), 0, nothing); if (!(n & 63)) dispatch_group_wait(g, DISPATCH_TIME_FOREVER); } dispatch_group_wait(g, DISPATCH_TIME_FOREVER); dispatch_release(g); }
static void f_apply(long n) { while (n--) dispatch_apply_f(16, dispatch_get_global_queue(0, 0), 0, (void (*)(void *, size_t))nothing); }
#endif
int main(int argc, char **argv) {
  snprintf(file, sizeof file, "/tmp/boundary-%d", getpid()); int f = open(file, O_CREAT | O_RDWR, 0600); char zero[4096] = { 0 }; write(f, zero, sizeof zero); close(f); pipe(a); pipe(b);
  trueprog = access("/usr/bin/true", X_OK) ? "/bin/true" : "/usr/bin/true";
  if (getenv("TRUEPROG")) trueprog = getenv("TRUEPROG");
  measure("getppid", f_getppid); measure("time of day", f_clock); measure("stat", f_stat); measure("stat, no such file", f_missing); measure("open and close", f_open); measure("create and unlink", f_create);
  measure("read 4 KB", f_pread); measure("pipe, write and read", f_pipe); measure("pipe between threads", f_pingpong); measure("mmap touch munmap", f_mmap); measure("mprotect twice", f_mprotect);
  measure("thread made and joined", f_thread); measure("condition between threads", f_cond); measure("lock, 4 threads", f_contend); measure("signal to itself", f_signal); measure("fork and wait", f_fork); measure("spawn true and wait", f_spawn); measure("sleep 1 ms", f_sleep);
#ifdef __APPLE__
  mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &port); mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &there); mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &back);
  measure("mach port made and freed", f_port); measure("mach message to itself", f_msg); measure("mach message between threads", f_msgpp); measure("vm_allocate and deallocate", f_vm); measure("mach_vm_region", f_region); measure("mach semaphore", f_sem); measure("task_info", f_info);
  measure("kqueue user event", f_kqueue); measure("run loop turn, idle", f_loop); measure("run loop turn with a block", f_loopwake); measure("global queue, per block", f_global); measure("dispatch_apply 16", f_apply);
#endif
  unlink(file); puts("END"); return 0;
}

// What Darling's frameworks ask of the system below them (libSystem), answered with glibc: macOS's sizes, numbers and structures on one side, Linux's on the other. Only what the frameworks were seen to ask for.
#define _GNU_SOURCE
#include <ftw.h>
#include <sys/wait.h>
#include "bare.h"
#include <arpa/inet.h>
#include <asm/prctl.h>
#include <ctype.h>
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <locale.h>
#include <malloc.h>
#include <math.h>
#include <poll.h>
#include <pthread.h>
#include <pwd.h>
#include <sched.h>
#include <semaphore.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/xattr.h>
#include <time.h>
#include <unistd.h>
#include <wctype.h>
#define CAT_(a, b) a##b
#define CAT(a, b) CAT_(a, b)
#define ENTRY(n, p) static const struct shim CAT(entry_, __COUNTER__) __attribute__((section("shims"), used)) = {n, (void *)(p)}
#define F(ret, name, ...) static ret g_##name(__VA_ARGS__); ENTRY("_" #name, g_##name); static ret g_##name(__VA_ARGS__)
#define FN(sym, ret, name, ...) static ret g_##name(__VA_ARGS__); ENTRY(sym, g_##name); static ret g_##name(__VA_ARGS__)
#define D(type, name, ...) type d_##name = __VA_ARGS__; ENTRY("_" #name, &d_##name)
typedef uint32_t port; typedef uint64_t u64;

// ---- errors ----
static __thread int guestError; enum { NONE = 0x7a7a };
static int toGuest(int e) { switch (e) { case EAGAIN: return 35; case EDEADLK: return 11; case ENOTEMPTY: return 66; case ENAMETOOLONG: return 63; case ELOOP: return 62; case ENOSYS: return 78; case EINPROGRESS: return 36; case EALREADY: return 37; case ENOTSOCK: return 38; case EADDRINUSE: return 48; case EADDRNOTAVAIL: return 49;
    case ENETUNREACH: return 51; case ECONNABORTED: return 53; case ECONNRESET: return 54; case EISCONN: return 56; case ENOTCONN: return 57; case ETIMEDOUT: return 60; case ECONNREFUSED: return 61; case EHOSTUNREACH: return 65; case ENODATA: return 93; case EOVERFLOW: return 84; case EOPNOTSUPP: return 102; case EILSEQ: return 92; case ECANCELED: return 89; } return e; }
static int toHost(int e) { for (int i = 1; i < 134; i++) if (toGuest(i) == e) return i; return e; }
F(int *, __error, void) { if (errno != NONE) { guestError = toGuest(errno); errno = NONE; } return &guestError; }
F(char *, strerror, int e) { return strerror(toHost(e)); }
F(int, strerror_r, int e, char *b, size_t n) { snprintf(b, n, "%s", strerror(toHost(e))); return 0; }

// ---- what each thread keeps ----
enum { SLOTS = 768 }; static void (*cleanup[SLOTS])(void *); static _Atomic int nextKey = 300; static __thread void **tsd;
static int isMain(void) { return getpid() == syscall(SYS_gettid); }
static void threadBegins(void) { tsd = calloc(SLOTS + 8, 8); tsd[0] = (void *)pthread_self(); tsd[1] = g___error(); tsd[3] = (void *)(long)(syscall(SYS_gettid) + 0x10000); syscall(SYS_arch_prctl, ARCH_SET_GS, tsd); }
static void threadEnds(void *p) { for (int round = 0; round < 4; round++) { int any = 0; for (int i = 0; i < SLOTS; i++) if (cleanup[i] && tsd[i]) { void *v = tsd[i]; tsd[i] = 0; cleanup[i](v); any = 1; } if (!any) break; } }
F(int, pthread_key_create, unsigned long *k, void (*d)(void *)) { *k = nextKey++; cleanup[*k] = d; return 0; }
F(int, pthread_key_delete, unsigned long k) { cleanup[k] = 0; return 0; }
F(int, pthread_key_init_np, int k, void (*d)(void *)) { cleanup[k] = d; return 0; }
F(void *, pthread_getspecific, unsigned long k) { if (!tsd) threadBegins(); return k < SLOTS ? tsd[k] : 0; }
F(int, pthread_setspecific, unsigned long k, void *v) { if (!tsd) threadBegins(); tsd[k] = v; return 0; }
struct begin { void *(*what)(void *); void *with; };
static void *thread(void *p) { struct begin b = *(struct begin *)p; free(p); void *r; threadBegins(); pthread_cleanup_push(threadEnds, 0); r = b.what(b.with); pthread_cleanup_pop(1); return r; }
static int makeThread(pthread_t *t, const pthread_attr_t *a, void *(*what)(void *), void *with) { struct begin *b = malloc(sizeof *b); b->what = what; b->with = with; return pthread_create(t, a, thread, b); }
F(int, pthread_create, pthread_t *t, const pthread_attr_t *a, void *(*what)(void *), void *with) { return makeThread(t, a, what, with); }
F(int, pthread_main_np, void) { return isMain(); }
F(void *, pthread_main_thread_np, void) { static pthread_t m; if (!m) m = pthread_self(); return (void *)m; }
F(port, pthread_mach_thread_np, pthread_t t) { return t == pthread_self() ? (port)(long)tsd[3] : 1; }
F(int, pthread_threadid_np, pthread_t t, u64 *id) { *id = syscall(SYS_gettid); return 0; }
F(int, pthread_setname_np, const char *n) { return 0; }
F(int, pthread_getname_np, pthread_t t, char *n, size_t s) { if (s) *n = 0; return 0; }
F(int, pthread_is_threaded_np, void) { return 1; }
F(int, pthread_attr_set_qos_class_np, void *a, int q, int r) { return 0; }
F(int, pthread_set_qos_class_self_np, int q, int r) { return 0; }
F(int, qos_class_main, void) { return 0x21; }
F(int, qos_class_self, void) { return 0x15; }
F(int, pthread_attr_setdetachstate, pthread_attr_t *a, int s) { return pthread_attr_setdetachstate(a, s == 2 ? PTHREAD_CREATE_DETACHED : PTHREAD_CREATE_JOINABLE); }
F(int, pthread_attr_setscope, pthread_attr_t *a, int s) { return 0; }
F(int, pthread_getugid_np, unsigned *u, unsigned *g) { *u = geteuid(); *g = getegid(); return 0; }
F(void *, pthread_get_stackaddr_np, pthread_t t) { pthread_attr_t a; void *b = 0; size_t s = 0; pthread_getattr_np(t, &a); pthread_attr_getstack(&a, &b, &s); pthread_attr_destroy(&a); return (char *)b + s; }
F(size_t, pthread_get_stacksize_np, pthread_t t) { pthread_attr_t a; void *b = 0; size_t s = 0; pthread_getattr_np(t, &a); pthread_attr_getstack(&a, &b, &s); pthread_attr_destroy(&a); return s; }

// ---- locks: macOS writes a mark into a lock that nobody has made yet ----
static pthread_mutex_t *M(void *p) {
    _Atomic uint32_t *s = p; uint32_t v = *s; if (v != 0x32AAABA7 && v != 0x32AAABA1 && v != 0x32AAABA2 && v != 0x32AAABA3) return p;
    static _Atomic int busy; while (atomic_exchange(&busy, 1)) sched_yield(); if (*s == v) { pthread_mutex_t m; pthread_mutexattr_t a; pthread_mutexattr_init(&a); pthread_mutexattr_settype(&a, v == 0x32AAABA2 ? PTHREAD_MUTEX_RECURSIVE : v == 0x32AAABA1 ? PTHREAD_MUTEX_ERRORCHECK : PTHREAD_MUTEX_NORMAL); pthread_mutex_init(&m, &a); memcpy((char *)p + 4, (char *)&m + 4, sizeof m - 4); atomic_thread_fence(memory_order_seq_cst); *s = 0; }
    busy = 0; return p; }
F(int, pthread_mutex_lock, void *m) { return toGuest(pthread_mutex_lock(M(m))); }
F(int, pthread_mutex_trylock, void *m) { return toGuest(pthread_mutex_trylock(M(m))); }
F(int, pthread_mutex_unlock, void *m) { return toGuest(pthread_mutex_unlock(M(m))); }
F(int, pthread_mutex_destroy, void *m) { return toGuest(pthread_mutex_destroy(M(m))); }
F(int, pthread_mutexattr_settype, pthread_mutexattr_t *a, int t) { return pthread_mutexattr_settype(a, t == 2 ? PTHREAD_MUTEX_RECURSIVE : t == 1 ? PTHREAD_MUTEX_ERRORCHECK : PTHREAD_MUTEX_NORMAL); }
F(int, pthread_mutexattr_setpolicy_np, void *a, int p) { return 0; }
static pthread_cond_t *C(void *p) { if (*(uint32_t *)p == 0x3CB0B1BB) memset(p, 0, sizeof(pthread_cond_t)); return p; }
F(int, pthread_cond_wait, void *c, void *m) { return pthread_cond_wait(C(c), M(m)); }
F(int, pthread_cond_timedwait, void *c, void *m, const struct timespec *t) { return toGuest(pthread_cond_timedwait(C(c), M(m), t)); }
F(int, pthread_cond_timedwait_relative_np, void *c, void *m, const struct timespec *r) { struct timespec t; clock_gettime(CLOCK_REALTIME, &t); t.tv_sec += r->tv_sec; t.tv_nsec += r->tv_nsec; if (t.tv_nsec > 999999999) { t.tv_nsec -= 1000000000; t.tv_sec++; } return toGuest(pthread_cond_timedwait(C(c), M(m), &t)); }
F(int, pthread_cond_signal, void *c) { return pthread_cond_signal(C(c)); }
F(int, pthread_cond_broadcast, void *c) { return pthread_cond_broadcast(C(c)); }
F(int, pthread_cond_destroy, void *c) { return pthread_cond_destroy(C(c)); }
static pthread_rwlock_t *R(void *p) { if (*(uint32_t *)p == 0x2DA8B3B4) memset(p, 0, sizeof(pthread_rwlock_t)); return p; }
F(int, pthread_rwlock_rdlock, void *l) { return toGuest(pthread_rwlock_rdlock(R(l))); }
F(int, pthread_rwlock_wrlock, void *l) { return toGuest(pthread_rwlock_wrlock(R(l))); }
F(int, pthread_rwlock_unlock, void *l) { return toGuest(pthread_rwlock_unlock(R(l))); }
F(int, pthread_rwlock_tryrdlock, void *l) { return toGuest(pthread_rwlock_tryrdlock(R(l))); }
F(int, pthread_rwlock_trywrlock, void *l) { return toGuest(pthread_rwlock_trywrlock(R(l))); }
static pthread_mutex_t onceLock; static void onceMake(void) { static _Atomic int done; if (!atomic_exchange(&done, 1)) { pthread_mutexattr_t a; pthread_mutexattr_init(&a); pthread_mutexattr_settype(&a, PTHREAD_MUTEX_RECURSIVE); pthread_mutex_init(&onceLock, &a); } }
F(int, pthread_once, long *o, void (*f)(void)) { if (o[0] == 0x4f4e4345) return 0; pthread_mutex_lock(&onceLock); if (o[0] != 0x4f4e4345 && o[1] != 1) { o[1] = 1; f(); o[0] = 0x4f4e4345; } pthread_mutex_unlock(&onceLock); return 0; }
static uint32_t me(void) { if (!tsd) threadBegins(); return (uint32_t)(long)tsd[3]; }
static void spin(_Atomic uint32_t *l, uint32_t with) { for (int n = 0;; n++) { uint32_t z = 0; if (atomic_compare_exchange_weak(l, &z, with)) return; if (n > 60) { if (n > 2000) usleep(200); else sched_yield(); } } }
F(void, os_unfair_lock_lock, void *l) { spin(l, me()); }
F(void, os_unfair_lock_lock_with_options, void *l, int o) { spin(l, me()); }
F(void, os_unfair_lock_lock_no_tsd, void *l, int o, int s) { spin(l, me()); }
F(bool, os_unfair_lock_trylock, void *l) { uint32_t z = 0; return atomic_compare_exchange_strong((_Atomic uint32_t *)l, &z, me()); }
F(void, os_unfair_lock_unlock, void *l) { atomic_store((_Atomic uint32_t *)l, 0); }
F(void, os_unfair_lock_unlock_no_tsd, void *l) { atomic_store((_Atomic uint32_t *)l, 0); }
F(void, os_unfair_lock_assert_owner, void *l) { }
F(void, os_unfair_lock_assert_not_owner, void *l) { }
struct again { _Atomic uint32_t lock; uint32_t count; };
F(void, os_unfair_recursive_lock_lock_with_options, struct again *l, int o) { if (l->lock == me()) { l->count++; return; } spin(&l->lock, me()); }
F(bool, os_unfair_recursive_lock_trylock, struct again *l) { if (l->lock == me()) { l->count++; return 1; } uint32_t z = 0; return atomic_compare_exchange_strong(&l->lock, &z, me()); }
F(void, os_unfair_recursive_lock_unlock, struct again *l) { if (l->count) l->count--; else atomic_store(&l->lock, 0); }
F(bool, os_unfair_recursive_lock_tryunlock4objc, struct again *l) { if (l->lock != me()) return 0; g_os_unfair_recursive_lock_unlock(l); return 1; }
F(void, OSSpinLockLock, void *l) { spin(l, 1); }
F(bool, OSSpinLockTry, void *l) { uint32_t z = 0; return atomic_compare_exchange_strong((_Atomic uint32_t *)l, &z, 1); }
F(void, OSSpinLockUnlock, void *l) { atomic_store((_Atomic uint32_t *)l, 0); }

// ---- counting without a lock ----
#define ADD(name, type, by) F(type, name, volatile type *v) { return __sync_add_and_fetch(v, by); }
ADD(OSAtomicIncrement32, int32_t, 1) ADD(OSAtomicIncrement32Barrier, int32_t, 1) ADD(OSAtomicDecrement32, int32_t, -1) ADD(OSAtomicDecrement32Barrier, int32_t, -1) ADD(OSAtomicIncrement64, int64_t, 1) ADD(OSAtomicIncrement64Barrier, int64_t, 1) ADD(OSAtomicDecrement64, int64_t, -1) ADD(OSAtomicDecrement64Barrier, int64_t, -1)
F(int32_t, OSAtomicAdd32, int32_t n, volatile int32_t *v) { return __sync_add_and_fetch(v, n); }
F(int32_t, OSAtomicAdd32Barrier, int32_t n, volatile int32_t *v) { return __sync_add_and_fetch(v, n); }
F(int64_t, OSAtomicAdd64, int64_t n, volatile int64_t *v) { return __sync_add_and_fetch(v, n); }
F(int64_t, OSAtomicAdd64Barrier, int64_t n, volatile int64_t *v) { return __sync_add_and_fetch(v, n); }
#define SWAP(name, type) F(bool, name, type a, type b, volatile type *v) { return __sync_bool_compare_and_swap(v, a, b); }
SWAP(OSAtomicCompareAndSwap32, int32_t) SWAP(OSAtomicCompareAndSwap32Barrier, int32_t) SWAP(OSAtomicCompareAndSwap64, int64_t) SWAP(OSAtomicCompareAndSwap64Barrier, int64_t) SWAP(OSAtomicCompareAndSwapInt, int) SWAP(OSAtomicCompareAndSwapIntBarrier, int) SWAP(OSAtomicCompareAndSwapLong, long) SWAP(OSAtomicCompareAndSwapLongBarrier, long)
F(bool, OSAtomicCompareAndSwapPtr, void *a, void *b, void *volatile *v) { return __sync_bool_compare_and_swap(v, a, b); }
F(bool, OSAtomicCompareAndSwapPtrBarrier, void *a, void *b, void *volatile *v) { return __sync_bool_compare_and_swap(v, a, b); }
F(void, OSMemoryBarrier, void) { __sync_synchronize(); }
F(bool, OSAtomicTestAndSet, uint32_t n, volatile void *a) { uint8_t m = 0x80 >> (n & 7); return __sync_fetch_and_or((uint8_t *)a + (n >> 3), m) & m; }
F(bool, OSAtomicTestAndSetBarrier, uint32_t n, volatile void *a) { return g_OSAtomicTestAndSet(n, a); }
F(bool, OSAtomicTestAndClear, uint32_t n, volatile void *a) { uint8_t m = 0x80 >> (n & 7); return __sync_fetch_and_and((uint8_t *)a + (n >> 3), ~m) & m; }

// ---- memory ----
struct zone { void *r1, *r2; size_t (*size)(void *, const void *); void *(*malloc)(void *, size_t); void *(*calloc)(void *, size_t, size_t); void *(*valloc)(void *, size_t); void (*free)(void *, void *); void *(*realloc)(void *, void *, size_t); void (*destroy)(void *); const char *name; void *bm, *bf, *intro; unsigned version; void *(*memalign)(void *, size_t, size_t); void *more[8]; };
F(void *, malloc_zone_malloc, void *z, size_t n) { return malloc(n); }
F(void *, malloc_zone_calloc, void *z, size_t n, size_t s) { return calloc(n, s); }
F(void *, malloc_zone_valloc, void *z, size_t n) { return memalign(4096, n); }
F(void, malloc_zone_free, void *z, void *p) { free(p); }
F(void *, malloc_zone_realloc, void *z, void *p, size_t n) { return realloc(p, n); }
F(void *, malloc_zone_memalign, void *z, size_t a, size_t n) { return memalign(a, n); }
static size_t zoneSize(void *z, const void *p) { return malloc_usable_size((void *)p); } static void zoneGone(void *z) { }
static struct zone zone = {0, 0, zoneSize, g_malloc_zone_malloc, g_malloc_zone_calloc, g_malloc_zone_valloc, g_malloc_zone_free, g_malloc_zone_realloc, zoneGone, "DefaultMallocZone", 0, 0, 0, 5, g_malloc_zone_memalign};
F(void *, malloc_default_zone, void) { return &zone; }
F(void *, malloc_default_purgeable_zone, void) { return &zone; }
F(void *, malloc_create_zone, size_t s, unsigned f) { struct zone *z = malloc(sizeof *z); *z = zone; z->name = 0; return z; }
F(void, malloc_destroy_zone, struct zone *z) { if (z != &zone) free(z); }
F(void, malloc_set_zone_name, struct zone *z, const char *n) { z->name = n ? strdup(n) : 0; }
F(const char *, malloc_get_zone_name, struct zone *z) { return z->name; }
F(unsigned, malloc_zone_batch_malloc, void *z, size_t n, void **r, unsigned k) { for (unsigned i = 0; i < k; i++) r[i] = malloc(n); return k; }
F(void, malloc_zone_batch_free, void *z, void **r, unsigned k) { while (k--) free(r[k]); }
F(size_t, malloc_size, const void *p) { return malloc_usable_size((void *)p); }
F(size_t, malloc_good_size, size_t n) { return n < 16 ? 16 : (n + 15) & ~15ul; }
static bool mine(const void *p) {  // a block of glibc's, or something else (code, constants, stack)?
    if (!p || (u64)p & 15) return 0; unsigned long o; if (bare_where(p, &o, 0) || ((u64)p >= 0x200000000000ull && (u64)p < 0x200040000000ull)) return 0; char here; if ((char *)p > &here - 65536 && (char *)p < &here + (8 << 20)) return 0; return 1; }
F(void *, malloc_zone_from_ptr, const void *p) { return mine(p) ? &zone : 0; }
F(void, malloc_make_purgeable, void *p) { }
F(int, malloc_make_nonpurgeable, void *p) { return 0; }
F(bool, malloc_zone_check, void *z) { return 1; }
F(void *, reallocf, void *p, size_t n) { void *q = realloc(p, n); if (!q && n) free(p); return q; }
F(void, __bzero, void *p, size_t n) { memset(p, 0, n); }
F(void *, memset_s, void *p, size_t m, int c, size_t n) { memset(p, c, n < m ? n : m); return 0; }
F(void *, _platform_memmove, void *a, const void *b, size_t n) { return memmove(a, b, n); }
F(void, memset_pattern4, void *b, const void *p, size_t n) { for (size_t i = 0; i < n; i++) ((char *)b)[i] = ((char *)p)[i & 3]; }
F(void, memset_pattern8, void *b, const void *p, size_t n) { for (size_t i = 0; i < n; i++) ((char *)b)[i] = ((char *)p)[i & 7]; }
F(void, memset_pattern16, void *b, const void *p, size_t n) { for (size_t i = 0; i < n; i++) ((char *)b)[i] = ((char *)p)[i & 15]; }
D(long, vm_page_size, 4096); D(long, vm_page_mask, 4095); D(int, vm_page_shift, 12); D(long, vm_kernel_page_size, 4096); D(port, mach_task_self_, 0x103);
static int anyMemory(void **a, size_t n, int f) { void *p = mmap(f & 1 ? 0 : *a, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); if (p == MAP_FAILED) return 3; *a = p; return 0; }
F(int, vm_allocate, port t, void **a, size_t n, int f) { return anyMemory(a, n, f); }
F(int, mach_vm_allocate, port t, void **a, size_t n, int f) { return anyMemory(a, n, f); }
F(int, vm_deallocate, port t, void *a, size_t n) { munmap(a, n); return 0; }
F(int, mach_vm_deallocate, port t, void *a, size_t n) { munmap(a, n); return 0; }
F(int, vm_copy, port t, const void *a, size_t n, void *b) { memmove(b, a, n); return 0; }
F(int, vm_protect, port t, void *a, size_t n, int max, int p) { return mprotect((void *)((u64)a & ~4095ul), n + ((u64)a & 4095), p & 7) ? 2 : 0; }
F(int, vm_remap, port t, void **a, size_t n, long mask, int f, port u, void *from, int copy, int *c, int *m, int inh) {  // block trampolines ask for this: a copy will do
    if (f & 1) *a = mmap(0, n, 7, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); else mprotect((void *)((u64)*a & ~4095ul), n, 7); memcpy(*a, from, n); *c = *m = 7; return 0; }
F(int, vm_read_overwrite, port t, const void *a, size_t n, void *b, size_t *got) { memcpy(b, a, n); *got = n; return 0; }
F(void *, mmap, void *a, size_t n, int p, int f, int fd, off_t o) { return mmap(a, n, p, (f & 0x1f) | (f & 0x40 ? MAP_NORESERVE : 0) | (f & 0x1000 ? MAP_ANONYMOUS : 0), f & 0x1000 ? -1 : fd, o); }
F(int, madvise, void *a, size_t n, int w) { return w < 5 ? madvise(a, n, w) : 0; }

// ---- files: paths of the guest's own system lie under BARE_ROOT ----
static const char *root = 0, *chosen[2];  // chosen: WORK and TREE, wherever they are
/* What a guest names absolutely lies under the root; only its scratch folder, devices, and the folders of whoever works here (home folders, and WORK and TREE of env.sh) are this computer's own. What the root lacks of /usr and /etc (time zones, fonts) is read from this computer, never written. */
static int under(const char *p, const char *d) { size_t n = strlen(d); return !strncmp(p, d, n) && (p[n] == '/' || !p[n]); }
static const char *way(const char *p, char *b) {
    if (!p || !root || *p != '/' || under(p, root)) return p;
    if (under(p, "/private/tmp")) return p + 8;
    for (int i = 0; i < 2; i++) if (chosen[i] && under(p, chosen[i])) return p;
    static const char *own[] = { "/tmp", "/dev", "/proc", "/home", "/root", "/mnt", 0 }; for (const char **o = own; *o; o++) if (under(p, *o)) return p;
    snprintf(b, 4096, "%s%s", root, p); return (under(p, "/usr") || under(p, "/etc") || under(p, "/bin")) && access(b, F_OK) && !access(p, F_OK) ? p : b; }
#define WAY(p) char b_[4096]; p = way(p, b_)
struct gstat { int32_t dev; uint16_t mode, nlink; u64 ino; uint32_t uid, gid; int32_t rdev; int32_t pad; struct timespec a, m, c, b; int64_t size, blocks; int32_t blksize; uint32_t flags, gen; int32_t spare; int64_t q[2]; };
static int st(int r, struct stat *s, struct gstat *g) { if (r) return r; memset(g, 0, sizeof *g); g->dev = s->st_dev; g->mode = s->st_mode; g->nlink = s->st_nlink; g->ino = s->st_ino; g->uid = s->st_uid; g->gid = s->st_gid; g->rdev = s->st_rdev; g->a = s->st_atim; g->m = s->st_mtim; g->c = s->st_ctim; g->b = s->st_ctim; g->size = s->st_size; g->blocks = s->st_blocks; g->blksize = s->st_blksize; return 0; }
FN("_stat$INODE64", int, stat64, const char *p, struct gstat *g) { struct stat s; WAY(p); return st(stat(p, &s), &s, g); }
FN("_lstat$INODE64", int, lstat64, const char *p, struct gstat *g) { struct stat s; WAY(p); return st(lstat(p, &s), &s, g); }
FN("_fstat$INODE64", int, fstat64, int f, struct gstat *g) { struct stat s; return st(fstat(f, &s), &s, g); }
static int atFlags(int f) { return f & 0x20 ? AT_SYMLINK_NOFOLLOW : 0; }
FN("_fstatat$INODE64", int, fstatat64, int f, const char *p, struct gstat *g, int w) { struct stat s; WAY(p); return st(fstatat(f == -2 ? AT_FDCWD : f, p, &s, atFlags(w)), &s, g); }
static int openFlags(int f) { return (f & 3) | (f & 4 ? O_NONBLOCK : 0) | (f & 8 ? O_APPEND : 0) | (f & 0x200 ? O_CREAT : 0) | (f & 0x400 ? O_TRUNC : 0) | (f & 0x800 ? O_EXCL : 0) | (f & 0x100 ? O_NOFOLLOW : 0) | (f & 0x100000 ? O_DIRECTORY : 0) | (f & 0x1000000 ? O_CLOEXEC : 0) | (f & 0x200000 ? O_NOFOLLOW | O_PATH : 0); }
F(int, open, const char *p, int f, ...) { va_list a; va_start(a, f); int m = va_arg(a, int); va_end(a); WAY(p); return open(p, openFlags(f), m & 07777); }
ENTRY("_open$NOCANCEL", g_open);
F(int, fcntl, int fd, int c, ...) { va_list a; va_start(a, c); void *x = va_arg(a, void *); va_end(a);
    if (c == 50) { char l[64]; snprintf(l, 64, "/proc/self/fd/%d", fd); ssize_t n = readlink(l, x, 1023); if (n < 0) return -1; ((char *)x)[n] = 0; return 0; } if (c == 67) c = F_DUPFD_CLOEXEC; else if (c == F_SETFL) x = (void *)(long)openFlags((long)x); else if (c == F_GETFL) { int f = fcntl(fd, c), r = f & 3; if (f < 0) return f; return r | (f & O_NONBLOCK ? 4 : 0) | (f & O_APPEND ? 8 : 0); } else if (c > 4) return 0; return fcntl(fd, c, x); }
F(char *, fsrealpath, const char *p, char *b) { WAY(p); char *r = realpath(p, b); size_t n = root ? strlen(root) : 0; if (r && n && !strncmp(r, root, n)) memmove(r, r + n, strlen(r + n) + 1); return r; }
ENTRY("_realpath$DARWIN_EXTSN", g_fsrealpath); ENTRY("_realpath", g_fsrealpath);
F(int, mkdir, const char *p, unsigned m) { WAY(p); return mkdir(p, m & 07777); }
F(int, rmdir, const char *p) { WAY(p); return rmdir(p); }
F(int, unlink, const char *p) { WAY(p); return unlink(p); }
F(int, remove, const char *p) { WAY(p); return remove(p); }
F(int, chmod, const char *p, unsigned m) { WAY(p); return chmod(p, m & 07777); }
F(int, chown, const char *p, uint32_t u, uint32_t g) { WAY(p); return chown(p, u, g); }
F(int, lchown, const char *p, uint32_t u, uint32_t g) { WAY(p); return lchown(p, u, g); }
F(int, truncate, const char *p, int64_t n) { WAY(p); return truncate(p, n); }
F(int, utimes, const char *p, const void *t) { WAY(p); return utimes(p, t); }
F(int, symlink, const char *a, const char *p) { WAY(p); return symlink(a, p); }
F(int, rename, const char *a, const char *p) { char o[4096]; a = way(a, o); WAY(p); return rename(a, p); }
F(int, link, const char *a, const char *p) { char o[4096]; a = way(a, o); WAY(p); return link(a, p); }
F(int, mkstemp, char *p) { char b[4096]; const char *w = way(p, b); if (w == p) return mkstemp(p); int f = mkstemp(b); memcpy(p, b + strlen(b) - strlen(p), strlen(p)); return f; }
F(int, access, const char *p, int m) { WAY(p); return access(p, m); }
F(char *, getcwd, char *b, size_t n) { char *r = getcwd(b, n); size_t l = root ? strlen(root) : 0; if (r && l && under(r, root)) { memmove(r, r + l, strlen(r + l) + 1); if (!*r) strcpy(r, "/"); } return r; }
F(ssize_t, readlink, const char *p, char *b, size_t n) { WAY(p); return readlink(p, b, n); }
F(FILE *, fopen, const char *p, const char *m) { WAY(p); return fopen(p, m); }
ENTRY("_fopen$DARWIN_EXTSN", g_fopen);
struct gdirent { u64 ino, off; uint16_t reclen, namlen; uint8_t type; char name[1024]; };
struct gdir { DIR *d; struct gdirent e; };
FN("_opendir$INODE64", void *, opendir64, const char *p) { WAY(p); DIR *d = opendir(p); if (!d) return 0; struct gdir *g = calloc(1, sizeof *g); g->d = d; return g; }
FN("_fdopendir$INODE64", void *, fdopendir64, int f) { DIR *d = fdopendir(f); if (!d) return 0; struct gdir *g = calloc(1, sizeof *g); g->d = d; return g; }
FN("_readdir$INODE64", void *, readdir64_, struct gdir *g) { struct dirent *e = readdir(g->d); if (!e) return 0; memset(&g->e, 0, sizeof g->e); g->e.ino = e->d_ino; g->e.type = e->d_type; g->e.namlen = strlen(e->d_name); g->e.reclen = sizeof g->e; memcpy(g->e.name, e->d_name, g->e.namlen + 1); return &g->e; }
FN("_readdir_r$INODE64", int, readdir_r64, struct gdir *g, struct gdirent *e, struct gdirent **r) { struct gdirent *x = g_readdir64_(g); if (x) { memcpy(e, x, 21 + x->namlen + 1); *r = e; } else *r = 0; return 0; }
F(int, closedir, struct gdir *g) { int r = closedir(g->d); free(g); return r; }
F(void, rewinddir, struct gdir *g) { rewinddir(g->d); }
F(int, dirfd, struct gdir *g) { return dirfd(g->d); }
struct gstatfs { uint32_t bsize; int32_t iosize; u64 blocks, bfree, bavail, files, ffree; int32_t fsid[2]; uint32_t owner, type, flags, sub; char typename[16], on[1024], from[1024]; uint32_t more[8]; };
static int sf(int r, struct statfs *s, struct gstatfs *g) { if (r) return r; memset(g, 0, sizeof *g); g->bsize = s->f_bsize; g->iosize = 1 << 20; g->blocks = s->f_blocks; g->bfree = s->f_bfree; g->bavail = s->f_bavail; g->files = s->f_files; g->ffree = s->f_ffree; strcpy(g->typename, "apfs"); strcpy(g->on, "/"); strcpy(g->from, "/dev/disk1s1"); return 0; }
FN("_statfs$INODE64", int, statfs64_, const char *p, struct gstatfs *g) { struct statfs s; WAY(p); return sf(statfs(p, &s), &s, g); }
FN("_fstatfs$INODE64", int, fstatfs64_, int f, struct gstatfs *g) { struct statfs s; return sf(fstatfs(f, &s), &s, g); }
FN("_getfsstat$INODE64", int, getfsstat64, struct gstatfs *g, int n, int f) { if (g && n >= (int)sizeof *g) g_statfs64_("/", g); return 1; }
F(ssize_t, getxattr, const char *p, const char *n, void *v, size_t s, uint32_t o, int f) { WAY(p); char k[300]; snprintf(k, 300, "user.%s", n); return f & 1 ? lgetxattr(p, k, v, s) : getxattr(p, k, v, s); }
F(int, setxattr, const char *p, const char *n, const void *v, size_t s, uint32_t o, int f) { WAY(p); char k[300]; snprintf(k, 300, "user.%s", n); return setxattr(p, k, v, s, 0); }
F(int, fsetxattr, int p, const char *n, const void *v, size_t s, uint32_t o, int f) { char k[300]; snprintf(k, 300, "user.%s", n); return fsetxattr(p, k, v, s, 0); }
F(int, removexattr, const char *p, const char *n, int f) { WAY(p); char k[300]; snprintf(k, 300, "user.%s", n); return removexattr(p, k); }
F(ssize_t, listxattr, const char *p, char *b, size_t s, int f) { WAY(p); char h[8192]; ssize_t n = listxattr(p, h, sizeof h), o = 0; if (n < 0) return n; for (char *c = h; c < h + n; c += strlen(c) + 1) if (!strncmp(c, "user.", 5)) { size_t l = strlen(c + 5) + 1; if (b && o + l <= s) memcpy(b + o, c + 5, l); o += l; } return o; }
F(int, getattrlist, const char *p, void *a, void *b, size_t n, unsigned long o) { errno = ENOTSUP; return -1; }
F(int, setattrlist, const char *p, void *a, void *b, size_t n, unsigned long o) { errno = ENOTSUP; return -1; }
F(int, fsgetpath, char *b, size_t n, void *f, u64 id) { errno = ENOTSUP; return -1; }
F(int, lchflags, const char *p, unsigned f) { return 0; }
F(int, chflags, const char *p, unsigned f) { return 0; }
F(int, copyfile, const char *a, const char *b, void *s, int f) { int i = open(a, O_RDONLY), o = open(b, O_WRONLY | O_CREAT | O_TRUNC, 0644); if (i < 0 || o < 0) return -1; char t[65536]; ssize_t n; while ((n = read(i, t, sizeof t)) > 0) if (write(o, t, n) != n) return -1; close(i); close(o); return 0; }
F(int, issetugid, void) { return 0; }
struct gpasswd { char *name, *passwd; uint32_t uid, gid; long change; char *class, *gecos, *dir, *shell; long expire; };
static struct gpasswd *pw(struct passwd *p) { static struct gpasswd g; if (!p) return 0; g = (struct gpasswd){p->pw_name, p->pw_passwd, p->pw_uid, p->pw_gid, 0, "", p->pw_gecos, getenv("HOME") ?: p->pw_dir, p->pw_shell, 0}; return &g; }
F(void *, getpwuid, uint32_t u) { return pw(getpwuid(u)); }
F(void *, getpwnam, const char *n) { return pw(getpwnam(n)); }
F(int, getpwuid_r, uint32_t u, struct gpasswd *p, char *b, size_t n, struct gpasswd **r) { struct gpasswd *x = pw(getpwuid(u)); if (x) { *p = *x; *r = p; } else *r = 0; return 0; }
F(int, getpwnam_r, const char *u, struct gpasswd *p, char *b, size_t n, struct gpasswd **r) { struct gpasswd *x = pw(getpwnam(u)); if (x) { *p = *x; *r = p; } else *r = 0; return 0; }
F(long, sysconf, int n) { switch (n) { case 29: return 4096; case 57: case 58: return sysconf(_SC_NPROCESSORS_ONLN); case 200: return sysconf(_SC_PHYS_PAGES); case 71: case 70: return 4096; case 5: return 1024; case 3: return 100; } return -1; }

// ---- text ----
struct runes { char magic[8], encoding[32]; void *get, *put; int invalid; uint32_t type[256]; int lower[256], upper[256]; char more[256]; }; static struct runes runes; ENTRY("__DefaultRuneLocale", &runes); D(void *, _CurrentRuneLocale, &runes);
static uint32_t kindOf(int c) { uint32_t t = 0; if (iswalpha(c)) t |= 0x100; if (iswcntrl(c)) t |= 0x200; if (c >= '0' && c <= '9') t |= 0x400 | (c - '0'); if (iswgraph(c)) t |= 0x800; if (iswlower(c)) t |= 0x1000; if (iswpunct(c)) t |= 0x2000; if (iswspace(c)) t |= 0x4000; if (iswupper(c)) t |= 0x8000; if (c < 128 && isxdigit(c)) t |= 0x10000 | (c > '9' ? (c & 15) + 9 : 0); if (c == ' ' || c == 9) t |= 0x20000; if (iswprint(c)) t |= 0x40000; return t; }
F(int, __maskrune, int c, unsigned long f) { return kindOf(c) & f; }
F(int, __tolower, int c) { return towlower(c); }
F(int, __toupper, int c) { return towupper(c); }
static locale_t L(void *l) { static locale_t c; if (!c) c = newlocale(LC_ALL_MASK, "C", 0); return l && l != (void *)-1 ? l : c; }
F(double, strtod_l, const char *s, char **e, void *l) { return strtod_l(s, e, L(l)); }
F(float, strtof_l, const char *s, char **e, void *l) { return strtof_l(s, e, L(l)); }
F(long, strtol_l, const char *s, char **e, int b, void *l) { return strtol(s, e, b); }
F(long long, strtoll_l, const char *s, char **e, int b, void *l) { return strtoll(s, e, b); }
F(unsigned long, strtoul_l, const char *s, char **e, int b, void *l) { return strtoul(s, e, b); }
F(unsigned long long, strtoull_l, const char *s, char **e, int b, void *l) { return strtoull(s, e, b); }
F(int, strncasecmp_l, const char *a, const char *b, size_t n, void *l) { return strncasecmp_l(a, b, n, L(l)); }
F(int, strcasecmp_l, const char *a, const char *b, void *l) { return strcasecmp_l(a, b, L(l)); }
F(int, snprintf_l, char *b, size_t n, void *l, const char *f, ...) { va_list a; va_start(a, f); int r = vsnprintf(b, n, f, a); va_end(a); return r; }
F(int, vsnprintf_l, char *b, size_t n, void *l, const char *f, va_list a) { return vsnprintf(b, n, f, a); }
F(int, printf, const char *f, ...) { va_list a; va_start(a, f); if (!strcmp(f, "@%ld\n")) { va_list b; va_copy(b, a); bare_case(va_arg(b, long)); va_end(b); } int r = vprintf(f, a); va_end(a); return r; }  // (the recorded calls tell which one comes: trace.h)
F(int, fprintf_l, FILE *o, void *l, const char *f, ...) { va_list a; va_start(a, f); int r = vfprintf(o, f, a); va_end(a); return r; }
F(char *, setlocale, int c, const char *n) { static const int to[] = {LC_ALL, LC_COLLATE, LC_CTYPE, LC_MONETARY, LC_NUMERIC, LC_TIME, LC_MESSAGES}; return setlocale(c < 7 ? to[c] : LC_ALL, n); }
F(void *, newlocale, int m, const char *n, void *b) { return newlocale(LC_ALL_MASK, "C", 0); }
D(FILE *, __stderrp, 0); D(FILE *, __stdoutp, 0); D(FILE *, __stdinp, 0);
F(void, __assert_rtn, const char *f, const char *file, int l, const char *e) { fprintf(stderr, "Assertion failed: (%s), function %s, file %s, line %d.\n", e, f, file, l); abort(); }
F(void, _os_assert_log, u64 c) { } F(void, _os_crash, const char *m) { fprintf(stderr, "crash: %s\n", m); abort(); }
F(void, abort_with_reason, int n, u64 c, const char *m, u64 f) { fprintf(stderr, "abort: %s\n", m); abort(); }
F(int, _simple_asl_log, int l, const char *f, const char *m) { return 0; }
F(void *, asl_open, const char *a, const char *b, int c) { return 0; } F(void *, asl_new, int t) { return 0; } F(int, asl_set, void *a, const char *k, const char *v) { return 0; } F(int, asl_send, void *a, void *m) { return 0; } F(void, asl_free, void *m) { } F(void, asl_close, void *m) { }
D(long, _os_log_default, 0); F(void *, os_log_create, const char *s, const char *c) { return &d__os_log_default; } F(bool, os_log_type_enabled, void *l, uint8_t t) { return 0; } F(void, os_release, void *o) { } F(void *, os_retain, void *o) { return o; }
F(void, _os_log_impl, void *d, void *l, uint8_t t, const char *f, void *b, uint32_t s) { } F(void, _os_log_debug_impl, void *d, void *l, uint8_t t, const char *f, void *b, uint32_t s) { } F(void, _os_log_error_impl, void *d, void *l, uint8_t t, const char *f, void *b, uint32_t s) { } F(void, _os_log_fault_impl, void *d, void *l, uint8_t t, const char *f, void *b, uint32_t s) { }
struct two { double a, b; }; F(struct two, __sincos_stret, double x) { return (struct two){sin(x), cos(x)}; } F(double, __exp10, double x) { return pow(10, x); } typedef float pair __attribute__((vector_size(16))); F(pair, __sincosf_stret, float x) { return (pair){sinf(x), cosf(x), 0, 0}; }
F(unsigned __int128, __udivti3, unsigned __int128 a, unsigned __int128 b) { return a / b; } F(__int128, __divti3, __int128 a, __int128 b) { return a / b; } F(unsigned __int128, __umodti3, unsigned __int128 a, unsigned __int128 b) { return a % b; }
F(int, fls, int v) { return v ? 32 - __builtin_clz(v) : 0; } F(int, flsl, long v) { return v ? 64 - __builtin_clzl(v) : 0; } F(int, flsll, long long v) { return v ? 64 - __builtin_clzll(v) : 0; }
F(uint32_t, arc4random, void) { uint32_t r; getrandom(&r, 4, 0); return r; } F(void, arc4random_buf, void *b, size_t n) { while (n) { size_t k = n > 256 ? 256 : n; getrandom(b, k, 0); b = (char *)b + k; n -= k; } } F(uint32_t, arc4random_uniform, uint32_t n) { return n ? g_arc4random() % n : 0; }
D(u64, __stack_chk_guard, 0xaa00ff55bb11ee22ull); F(void, __stack_chk_fail, void) { fprintf(stderr, "stack smashed\n"); abort(); }
D(const char *, __progname, "bare"); F(const char *, getprogname, void) { return d___progname; } F(void, setprogname, const char *n) { }

// ---- time ----
F(u64, mach_absolute_time, void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; } ENTRY("_mach_continuous_time", g_mach_absolute_time); ENTRY("_mach_approximate_time", g_mach_absolute_time);
F(int, mach_timebase_info, uint32_t *i) { i[0] = i[1] = 1; return 0; }
static int clockOf(int c) { return c == 0 ? CLOCK_REALTIME : c == 12 ? CLOCK_PROCESS_CPUTIME_ID : c == 16 ? CLOCK_THREAD_CPUTIME_ID : CLOCK_MONOTONIC; }
F(int, clock_gettime, int c, struct timespec *t) { return clock_gettime(clockOf(c), t); } F(u64, clock_gettime_nsec_np, int c) { struct timespec t; clock_gettime(clockOf(c), &t); return t.tv_sec * 1000000000ull + t.tv_nsec; } F(int, clock_getres, int c, struct timespec *t) { return clock_getres(clockOf(c), t); }

// ---- Mach's ports, as far as run loops and NSPort need them: queues in this process ----
struct message { struct message *next; uint32_t size; char body[]; };
struct harbour { int kind; /* 1 port, 2 set, 3 timer */ struct message *first, *last; port in[16]; /* a port may lie in several sets: a run loop's wake-up port is in one for each mode */ u64 due; int refs; }; static struct harbour harbours[4096]; static int highest; static pthread_mutex_t sea = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t tide;
enum { BASE = 0x1000 }; static struct harbour *H(port p) { return p >= BASE && p < BASE + 4096 && harbours[p - BASE].kind ? &harbours[p - BASE] : 0; }
static port newHarbour(int kind) { pthread_mutex_lock(&sea); int i = 0; for (i = 1; i < 4096; i++) if (!harbours[i].kind) break; memset(&harbours[i], 0, sizeof harbours[i]); harbours[i].kind = kind; harbours[i].refs = 1; if (i > highest) highest = i; pthread_mutex_unlock(&sea); return BASE + i; }
static bool lies(struct harbour *h, port s) { for (int k = 0; k < 16; k++) if (h->in[k] == s) return true; return false; } static void lay(struct harbour *h, port s) { if (!lies(h, s)) for (int k = 0; k < 16; k++) if (!h->in[k]) { h->in[k] = s; break; } } static void lift(struct harbour *h, port s) { for (int k = 0; k < 16; k++) if (h->in[k] == s) h->in[k] = 0; }
F(int, mach_port_allocate, port t, int right, port *n) { *n = newHarbour(right == 3 ? 2 : 1); return 0; }
F(int, mach_port_construct, port t, void *o, u64 c, port *n) { *n = newHarbour(1); return 0; }
F(port, mach_reply_port, void) { return newHarbour(1); }
static void sink(port p) { pthread_mutex_lock(&sea); struct harbour *h = H(p); if (h) { for (struct message *m = h->first, *n; m; m = n) { n = m->next; free(m); } if (h->kind == 2) for (int i = 1; i <= highest; i++) lift(&harbours[i], p); memset(h, 0, sizeof *h); } pthread_mutex_unlock(&sea); }
F(int, mach_port_deallocate, port t, port n) { return 0; } F(int, mach_port_destroy, port t, port n) { sink(n); return 0; } F(int, mach_port_mod_refs, port t, port n, int right, int d) { if (right == 1 && d < 0) sink(n); return 0; } F(int, mach_port_insert_right, port t, port n, port p, int k) { return 0; }
F(int, mach_port_insert_member, port t, port n, port s) { struct harbour *h = H(n); if (!h) return 15; pthread_mutex_lock(&sea); lay(h, s); pthread_cond_broadcast(&tide); pthread_mutex_unlock(&sea); return 0; } F(int, mach_port_extract_member, port t, port n, port s) { struct harbour *h = H(n); if (h) lift(h, s); return 0; } F(int, mach_port_move_member, port t, port n, port s) { struct harbour *h = H(n); if (!h) return 15; pthread_mutex_lock(&sea); memset(h->in, 0, sizeof h->in); if (s) lay(h, s); pthread_cond_broadcast(&tide); pthread_mutex_unlock(&sea); return 0; }
F(int, mach_port_set_attributes, port t, port n, int f, void *i, int c) { return 0; } F(int, mach_port_get_attributes, port t, port n, int f, void *i, int *c) { memset(i, 0, *c * 4); return 0; } F(int, mach_port_type, port t, port n, uint32_t *k) { struct harbour *h = H(n); if (!h) return 15; *k = h->kind == 2 ? 1 << 19 : 3 << 16; return 0; } F(int, mach_port_get_refs, port t, port n, int r, uint32_t *c) { *c = H(n) ? 1 : 0; return 0; }
F(int, mach_port_request_notification, port t, port n, int id, int s, port p, int k, port *o) { *o = 0; return 0; }
F(port, mk_timer_create, void) { return newHarbour(3); } F(int, mk_timer_destroy, port p) { sink(p); return 0; } F(int, mk_timer_arm, port p, u64 due) { pthread_mutex_lock(&sea); struct harbour *h = H(p); if (h) h->due = due ?: 1; pthread_cond_broadcast(&tide); pthread_mutex_unlock(&sea); return 0; } F(int, mk_timer_cancel, port p, u64 *r) { pthread_mutex_lock(&sea); struct harbour *h = H(p); if (h) h->due = 0; pthread_mutex_unlock(&sea); if (r) *r = 0; return 0; }
struct mhead { uint32_t bits, size; port remote, local; uint32_t voucher; int32_t id; };
static int sendTo(port p, const struct mhead *m, uint32_t size) { pthread_mutex_lock(&sea); struct harbour *h = H(p); if (!h) { pthread_mutex_unlock(&sea); return 0x10000003; } struct message *n = malloc(sizeof *n + size); n->next = 0; n->size = size; memcpy(n->body, m, size); struct mhead *b = (void *)n->body; port r = b->remote; b->remote = b->local; b->local = r; b->size = size; if (h->last) h->last->next = n; else h->first = n; h->last = n; pthread_cond_broadcast(&tide); pthread_mutex_unlock(&sea); return 0; }
static int receive(struct mhead *m, uint32_t room, port from, bool limited, uint32_t ms) {
    u64 end = g_mach_absolute_time() + ms * 1000000ull; pthread_mutex_lock(&sea);
    for (;;) {
        struct harbour *w = H(from); if (!w) { pthread_mutex_unlock(&sea); return 0x10004002; } u64 now = g_mach_absolute_time(), next = 0;
        for (int i = 1; i <= highest; i++) { struct harbour *h = &harbours[i]; if (!h->kind || (BASE + i != from && !(w->kind == 2 && lies(h, from)))) continue;
            if (h->kind == 3 && h->due) { if (h->due <= now) { h->due = 0; memset(m, 0, room < 60 ? room : 60); m->size = 48; m->local = BASE + i; pthread_mutex_unlock(&sea); return 0; } if (!next || h->due < next) next = h->due; }
            if (h->first) { struct message *x = h->first; if (x->size + 8 > room) { pthread_mutex_unlock(&sea); m->size = x->size; return 0x10004004; } h->first = x->next; if (!h->first) h->last = 0; pthread_mutex_unlock(&sea); memcpy(m, x->body, x->size); memset((char *)m + x->size, 0, room - x->size < 52 ? room - x->size : 52); free(x); return 0; } }
        if (limited && now >= end) { pthread_mutex_unlock(&sea); return 0x10004003; }
        if (limited && (!next || end < next)) next = end;
        if (next) { struct timespec t; clock_gettime(CLOCK_REALTIME, &t); u64 d = next - now; t.tv_sec += d / 1000000000; t.tv_nsec += d % 1000000000; if (t.tv_nsec > 999999999) { t.tv_nsec -= 1000000000; t.tv_sec++; } pthread_cond_timedwait(&tide, &sea, &t); } else pthread_cond_wait(&tide, &sea);
    } }
F(int, mach_msg, struct mhead *m, int o, uint32_t ss, uint32_t rs, port rn, uint32_t ms, port n) { if (o & 1) { int r = sendTo(m->remote, m, ss); if (r) return r; } return o & 2 ? receive(m, rs, rn, o & 0x100, ms) : 0; }
F(void, mach_msg_destroy, void *m) { } F(const char *, mach_error_string, int e) { return "(ipc) error"; } F(int, task_get_special_port, port t, int w, port *p) { *p = 0x200; return 0; } /* objc4 looks where every thread stands before it frees old method caches; here it is told of the one that asks */ F(int, task_threads, port t, port **l, uint32_t *c) { port *a = mmap(0, 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); *a = me(); *l = a; *c = 1; return 0; } F(int, task_info, port t, int f, int *i, uint32_t *c) { memset(i, 0, *c * 4); if (f == 20) { unsigned long a = 0, b = 0; FILE *s = fopen("/proc/self/statm", "r"); if (s) { if (fscanf(s, "%lu %lu", &a, &b) != 2) b = 0; fclose(s); } ((u64 *)i)[1] = b * 4096; } return 0; } F(port, mach_thread_self, void) { return me(); } F(port, mach_host_self, void) { return 0x201; }
D(port, bootstrap_port, 0x200); F(int, bootstrap_look_up2, port b, const char *n, port *p, int pid, u64 f) { *p = 0; return 1102; } F(int, bootstrap_look_up, port b, const char *n, port *p) { *p = 0; return 1102; } F(int, bootstrap_check_in, port b, const char *n, port *p) { *p = newHarbour(1); return 0; } F(int, bootstrap_register, port b, const char *n, port p) { return 0; } F(int, bootstrap_register2, port b, const char *n, port p, u64 f) { return 0; } F(const char *, bootstrap_strerror, int e) { return "unknown service"; }
F(void *, voucher_mach_msg_adopt, void *m) { return 0; } F(void, voucher_mach_msg_revert, void *s) { } F(void *, voucher_copy, void) { return 0; }
F(int, _vproc_transaction_begin, void) { return 0; }

// ---- signals: macOS counts them differently ----
static const char signalOf[32] = {0, 1, 2, 3, 4, 5, 6, 0, 8, 9, 7, 11, 31, 13, 14, 15, 23, 19, 20, 18, 17, 21, 22, 29, 24, 25, 26, 27, 28, 0, 10, 12}; static int hostSignal(int n) { return n > 0 && n < 32 ? signalOf[n] : n; } static int guestSignal(int n) { for (int i = 1; i < 32; i++) if (signalOf[i] == n) return i; return n; }
struct gaction { void *f; uint32_t mask; int flags; }; static void *handlers[65]; static char fullHandlers[65]; static void handle(int n, siginfo_t *i, void *c) { int g = guestSignal(n); void *f = handlers[n]; if (!f) return; if (!fullHandlers[n]) ((void (*)(int))f)(g); else { struct { int no, err, code, pid, uid, status; void *at; u64 value; long band; long pad[7]; } s = {g, 0, i->si_code, i->si_pid, i->si_uid, i->si_status, i->si_addr}; ((void (*)(int, void *, void *))f)(g, &s, c); } }
static void toSet(uint32_t m, sigset_t *s) { sigemptyset(s); for (int i = 1; i < 32; i++) if (m >> (i - 1) & 1 && signalOf[i] && signalOf[i] != SIGTRAP) sigaddset(s, signalOf[i]); } static uint32_t fromSet(const sigset_t *s) { uint32_t m = 0; for (int i = 1; i < 32; i++) if (signalOf[i] && sigismember(s, signalOf[i]) == 1) m |= 1u << (i - 1); return m; }
F(int, sigaction, int n, const struct gaction *a, struct gaction *o) { int h = hostSignal(n); if (!h) return 0; struct sigaction was, now; memset(&now, 0, sizeof now); void *old = handlers[h]; int full = fullHandlers[h]; if (a) { toSet(a->mask, &now.sa_mask); now.sa_flags = SA_SIGINFO | (a->flags & 2 ? SA_RESTART : 0) | (a->flags & 1 ? SA_ONSTACK : 0) | (a->flags & 4 ? (int)SA_RESETHAND : 0) | (a->flags & 8 ? SA_NOCLDSTOP : 0) | (a->flags & 0x10 ? SA_NODEFER : 0) | (a->flags & 0x20 ? SA_NOCLDWAIT : 0); if ((long)a->f == 0 || (long)a->f == 1) { now.sa_handler = a->f; now.sa_flags &= ~SA_SIGINFO; } else now.sa_sigaction = handle; handlers[h] = a->f; fullHandlers[h] = a->flags >> 6 & 1; }
    if (sigaction(h, a ? &now : 0, &was)) return -1; if (o) { o->f = was.sa_flags & SA_SIGINFO && was.sa_sigaction == handle ? old : was.sa_handler == SIG_IGN ? SIG_IGN : 0; o->mask = fromSet(&was.sa_mask); o->flags = (full ? 0x40 : 0) | (was.sa_flags & SA_RESTART ? 2 : 0); } return 0; }
F(void *, signal, int n, void *f) { struct gaction a = {f, 0, 2}, o = {0}; return g_sigaction(n, &a, &o) ? (void *)-1 : o.f; } F(int, kill, int p, int n) { return kill(p, hostSignal(n)); } F(int, killpg, int p, int n) { return killpg(p, hostSignal(n)); } F(int, raise, int n) { return raise(hostSignal(n)); } F(int, pthread_kill, pthread_t t, int n) { return toGuest(pthread_kill(t, hostSignal(n))); }
F(int, sigprocmask, int how, const uint32_t *n, uint32_t *o) { sigset_t a, b; if (n) toSet(*n, &a); int r = pthread_sigmask(how - 1, n ? &a : 0, &b); if (o) *o = fromSet(&b); return r; } ENTRY("_pthread_sigmask", g_sigprocmask); F(int, sigpending, uint32_t *o) { sigset_t s; int r = sigpending(&s); *o = fromSet(&s); return r; } F(int, sigsuspend, const uint32_t *m) { sigset_t s; toSet(*m, &s); return sigsuspend(&s); } F(int, sigwait, const uint32_t *m, int *n) { sigset_t s; toSet(*m, &s); int r = sigwait(&s, n); *n = guestSignal(*n); return r; }
static int state(int s) { return WIFSIGNALED(s) ? (s & ~0x7f) | guestSignal(WTERMSIG(s)) : WIFSTOPPED(s) ? 0x7f | guestSignal(WSTOPSIG(s)) << 8 : s; } F(int, wait4, int p, int *s, int f, void *u) { int x = 0, r = wait4(p, &x, f & 3, u); if (r > 0 && s) *s = state(x); return r; } F(int, waitpid, int p, int *s, int f) { return g_wait4(p, s, f, 0); } ENTRY("_waitpid$NOCANCEL", g_waitpid); F(int, wait, int *s) { return g_wait4(-1, s, 0, 0); }

#include <sys/ioctl.h>
struct block { void *isa; int flags, reserved; void (*invoke)(void *, ...); };
#include "queues.c"

// ---- XPC: nobody answers ----
struct xpc { void *isa; const void *type; union { int64_t i; double d; const char *s; }; size_t n; struct xpc **v; char **k; }; static char xpcTypes[16];
ENTRY("__xpc_type_connection", &xpcTypes[1]); ENTRY("__xpc_type_error", &xpcTypes[2]); ENTRY("__xpc_type_dictionary", &xpcTypes[3]); ENTRY("__xpc_type_array", &xpcTypes[4]); ENTRY("__xpc_type_string", &xpcTypes[5]); ENTRY("__xpc_type_int64", &xpcTypes[6]); ENTRY("__xpc_type_uint64", &xpcTypes[7]); ENTRY("__xpc_type_bool", &xpcTypes[8]); ENTRY("__xpc_type_data", &xpcTypes[9]); ENTRY("__xpc_type_date", &xpcTypes[10]); ENTRY("__xpc_type_double", &xpcTypes[11]); ENTRY("__xpc_type_null", &xpcTypes[12]); ENTRY("__xpc_type_uuid", &xpcTypes[13]); ENTRY("__xpc_type_endpoint", &xpcTypes[14]);
static struct xpc xpcInvalid = {0, &xpcTypes[2]}, xpcInterrupted = {0, &xpcTypes[2]}, xpcEnd = {0, &xpcTypes[2]}, xpcYes = {0, &xpcTypes[8], {1}}, xpcNo = {0, &xpcTypes[8]}; static void *xpcClass; void bare_xpc_ready(void) { xpcClass = bare_lookup("_OBJC_CLASS_$_OS_xpc_object"); xpcInvalid.isa = xpcInterrupted.isa = xpcEnd.isa = xpcYes.isa = xpcNo.isa = xpcClass; } ENTRY("__xpc_error_connection_invalid", &xpcInvalid); ENTRY("__xpc_error_connection_interrupted", &xpcInterrupted); ENTRY("__xpc_error_termination_imminent", &xpcEnd); ENTRY("__xpc_bool_true", &xpcYes); ENTRY("__xpc_bool_false", &xpcNo);
static struct xpc *X(int t) { struct xpc *x = calloc(1, sizeof *x); x->type = &xpcTypes[t]; x->isa = xpcClass; return x; } F(const void *, xpc_get_type, struct xpc *x) { return x->type; } F(void *, xpc_retain, void *x) { return x; } F(void, xpc_release, void *x) { }
F(void *, xpc_connection_create_mach_service, const char *n, void *q, u64 f) { return X(1); } F(void *, xpc_connection_create, const char *n, void *q) { return X(1); } F(void, xpc_connection_set_event_handler, void *c, void *b) { } F(void, xpc_connection_resume, void *c) { } F(void, xpc_connection_activate, void *c) { } F(void, xpc_connection_suspend, void *c) { } F(void, xpc_connection_cancel, void *c) { } F(void, xpc_connection_send_message, void *c, void *m) { } F(void *, xpc_connection_send_message_with_reply_sync, void *c, void *m) { return &xpcInvalid; } F(void, xpc_connection_send_message_with_reply, void *c, void *m, void *q, struct block *b) { ((void (*)(void *, void *))b->invoke)(b, &xpcInvalid); } F(void, xpc_connection_set_target_queue, void *c, void *q) { } F(void, xpc_connection_send_barrier, void *c, struct block *b) { b->invoke(b); }
F(void *, xpc_dictionary_create, const char **k, struct xpc **v, size_t n) { struct xpc *x = X(3); return x; } static void setIn(struct xpc *d, const char *k, struct xpc *v) { for (size_t i = 0; i < d->n; i++) if (!strcmp(d->k[i], k)) { d->v[i] = v; return; } d->k = realloc(d->k, (d->n + 1) * 8); d->v = realloc(d->v, (d->n + 1) * 8); d->k[d->n] = strdup(k); d->v[d->n++] = v; } F(void *, xpc_dictionary_get_value, struct xpc *d, const char *k) { for (size_t i = 0; d && i < d->n; i++) if (!strcmp(d->k[i], k)) return d->v[i]; return 0; } F(void, xpc_dictionary_set_value, struct xpc *d, const char *k, struct xpc *v) { setIn(d, k, v); } F(void, xpc_dictionary_set_string, struct xpc *d, const char *k, const char *s) { struct xpc *x = X(5); x->s = strdup(s); setIn(d, k, x); } F(void, xpc_dictionary_set_int64, struct xpc *d, const char *k, int64_t i) { struct xpc *x = X(6); x->i = i; setIn(d, k, x); } F(void, xpc_dictionary_set_uint64, struct xpc *d, const char *k, int64_t i) { struct xpc *x = X(7); x->i = i; setIn(d, k, x); } F(void, xpc_dictionary_set_bool, struct xpc *d, const char *k, bool i) { setIn(d, k, i ? &xpcYes : &xpcNo); }
F(int64_t, xpc_dictionary_get_int64, struct xpc *d, const char *k) { struct xpc *x = g_xpc_dictionary_get_value(d, k); return x ? x->i : 0; } ENTRY("_xpc_dictionary_get_uint64", g_xpc_dictionary_get_int64); F(bool, xpc_dictionary_get_bool, struct xpc *d, const char *k) { return g_xpc_dictionary_get_int64(d, k); } F(const char *, xpc_dictionary_get_string, struct xpc *d, const char *k) { struct xpc *x = g_xpc_dictionary_get_value(d, k); return x ? x->s : 0; } F(size_t, xpc_dictionary_get_count, struct xpc *d) { return d->n; } F(void *, xpc_array_create, struct xpc **v, size_t n) { struct xpc *x = X(4); x->n = n; x->v = calloc(n + 1, 8); for (size_t i = 0; i < n; i++) x->v[i] = v[i]; return x; } F(size_t, xpc_array_get_count, struct xpc *a) { return a->n; } F(void *, xpc_array_get_value, struct xpc *a, size_t i) { return a->v[i]; } F(void, xpc_array_append_value, struct xpc *a, struct xpc *v) { a->v = realloc(a->v, (a->n + 1) * 8); a->v[a->n++] = v; } F(void, xpc_transaction_begin, void) { } F(void, xpc_transaction_end, void) { }


F(void *, xpc_int64_create, int64_t i) { struct xpc *x = X(6); x->i = i; return x; } F(void *, xpc_uint64_create, int64_t i) { struct xpc *x = X(7); x->i = i; return x; } F(void *, xpc_bool_create, bool b) { return b ? &xpcYes : &xpcNo; } F(void *, xpc_null_create, void) { return X(12); } F(void *, xpc_double_create, double d) { struct xpc *x = X(11); x->d = d; return x; } F(void *, xpc_date_create, int64_t i) { struct xpc *x = X(10); x->i = i; return x; } F(void *, xpc_string_create, const char *s) { struct xpc *x = X(5); x->s = strdup(s); return x; } F(void *, xpc_data_create, const void *b, size_t n) { struct xpc *x = X(9); char *c = malloc(n + 1); memcpy(c, b, n); x->s = c; x->n = n; return x; } F(void *, xpc_uuid_create, const void *b) { struct xpc *x = X(13); char *c = malloc(16); memcpy(c, b, 16); x->s = c; return x; }
F(int64_t, xpc_int64_get_value, struct xpc *x) { return x->i; } ENTRY("_xpc_uint64_get_value", g_xpc_int64_get_value); ENTRY("_xpc_date_get_value", g_xpc_int64_get_value); F(bool, xpc_bool_get_value, struct xpc *x) { return x->i; } F(double, xpc_double_get_value, struct xpc *x) { return x->d; } F(const char *, xpc_string_get_string_ptr, struct xpc *x) { return x->s; } F(size_t, xpc_string_get_length, struct xpc *x) { return strlen(x->s); } F(const void *, xpc_data_get_bytes_ptr, struct xpc *x) { return x->s; } F(size_t, xpc_data_get_length, struct xpc *x) { return x->n; } ENTRY("_xpc_uuid_get_bytes", g_xpc_data_get_bytes_ptr); F(bool, xpc_dictionary_apply, struct xpc *d, struct block *b) { for (size_t i = 0; i < d->n; i++) if (!((bool (*)(void *, const char *, void *))b->invoke)(b, d->k[i], d->v[i])) return 0; return 1; } F(bool, xpc_array_apply, struct xpc *a, struct block *b) { for (size_t i = 0; i < a->n; i++) if (!((bool (*)(void *, size_t, void *))b->invoke)(b, i, a->v[i])) return 0; return 1; } F(char *, xpc_copy_description, void *x) { return strdup("<xpc>"); }
F(int, atexit, void (*f)(void)) { return atexit(f); } F(int, pthread_atfork, void *a, void *b, void *c) { return 0; } F(void, _tlv_bootstrap, void) { abort(); } F(long, _vproc_transaction_count, void) { return 0; } F(void, _vproc_transactions_enable, void) { } F(void, _vproc_transaction_end, void *a, void *b) { } F(void, _vproc_transaction_try_exit, int s) { } F(int, thread_suspend, port t) { return 5; } F(int, thread_resume, port t) { return 5; }

// ---- the loader and the program ----
static char applePath[4200] = "executable_path=/bare"; const char *bare_apple[] = {applePath, 0}; static int gc; static char **gv; static char program[4096];
F(int, _dyld_image_count, void) { return bare_image_count(); }
FN("__dyld_image_count", int, dyld_count, void) { return bare_image_count(); } FN("__dyld_get_image_name", const char *, dyld_name, int i) { return i == bare_image_count() - 1 ? program : bare_image_name(i); } FN("__dyld_get_image_header", void *, dyld_head, int i) { return bare_image_head(i); } FN("__dyld_get_image_vmaddr_slide", long, dyld_slide, int i) { return 0; } FN("__dyld_get_image_slide", long, dyld_slide2, void *h) { return 0; } FN("__dyld_register_func_for_remove_image", void, dyld_remove, void *f) { } FN("__dyld_register_func_for_add_image", void, dyld_add, void (*f)(const void *, long)) { for (int i = 0; i < bare_image_count(); i++) f(bare_image_head(i), 0); }
FN("__dyld_get_shared_cache_range", void *, dyld_cache, size_t *n) { *n = 0; return 0; } FN("__dyld_get_objc_selector", void *, dyld_sel, const char *n) { return 0; } FN("__dyld_for_each_objc_class", void, dyld_fc, const char *n, void *b) { } FN("__dyld_for_each_objc_protocol", void, dyld_fp, const char *n, void *b) { } FN("__dyld_is_memory_immutable", bool, dyld_im, const void *a, size_t n) { u64 p = (u64)a; return p >= 0x200000000000ull && p < 0x200040000000ull && 0; } FN("__dyld_get_dlopen_image_header", void *, dyld_dh, void *h) { return h; }
F(bool, dyld_shared_cache_some_image_overridden, void) { return 1; } F(uint32_t, dyld_get_program_sdk_version, void) { static uint32_t v; if (!v) { const char *e = getenv("BARE_SDK"); v = e ? (uint32_t)atoi(e) << 16 | (strchr(e, '.') ? (uint32_t)atoi(strchr(e, '.') + 1) << 8 : 0) : 27 << 16; } return v; } F(uint32_t, dyld_get_active_platform, void) { return 1; } F(uint32_t, dyld_get_program_min_os_version, void) { return 11 << 16; } struct build { uint32_t platform, version; }; F(bool, dyld_program_sdk_at_least, struct build b) { return b.platform != 1 && b.platform != ~0u ? 0 : g_dyld_get_program_sdk_version() >= b.version; } F(bool, dyld_program_minos_at_least, struct build b) { return b.platform == 1 && b.version <= 11 << 16; } F(bool, dyld_process_is_restricted, void) { return 0; } F(const char *, dyld_shared_cache_file_path, void) { return 0; }
F(const char *, dyld_image_path_containing_address, const void *a) { int i = -1; unsigned long o; if ((u64)a < 0x200000000000ull || (u64)a >= 0x200040000000ull) return 0; for (int k = 0; k < bare_image_count(); k++) if (bare_image_head(k) <= a) i = k; return i < 0 ? 0 : g_dyld_name(i); } F(void *, dyld_image_header_containing_address, const void *a) { void *h = 0; if ((u64)a < 0x200000000000ull || (u64)a >= 0x200040000000ull) return 0; for (int k = 0; k < bare_image_count(); k++) if (bare_image_head(k) <= a) h = bare_image_head(k); return h; }
struct dlinfo { const char *file; void *base; const char *name; void *at; }; F(int, dladdr, const void *a, struct dlinfo *i) { unsigned long o; const char *f = g_dyld_image_path_containing_address(a); if (!f) return dladdr(a, (Dl_info *)i); i->file = f; i->base = g_dyld_image_header_containing_address(a); const char *n = bare_where(a, &o, 0); i->name = n ? n + (*n == '_') : 0; i->at = n ? (char *)a - o : 0; return 1; }
static const char *lastError; F(void *, dlopen, const char *p, int m) { lastError = 0; if (!p) return (void *)-2; const char *b = strrchr(p, '/'); b = b ? b + 1 : p; for (int i = 0; i < bare_image_count(); i++) { const char *n = bare_image_name(i), *c = strrchr(n, '/'); c = c ? c + 1 : n; if (!strcmp(n, p) || !strcmp(b, c)) return bare_image_head(i); } if (!strncmp(p, "/usr/lib/libSystem", 18) || !strncmp(p, "/usr/lib/system/", 16)) return (void *)-2; lastError = "image not found"; return 0; } F(bool, dlopen_preflight, const char *p) { return g_dlopen(p, 0) != 0; } F(char *, dlerror, void) { const char *e = lastError; lastError = 0; return (char *)e; } F(int, dlclose, void *h) { return 0; }
static u64 hostFor(const char *n) { for (const struct shim *s = &__start_shims; s < &__stop_shims; s++) if (!strcmp(n, s->name)) return (u64)s->at; return 0; }
F(void *, dlsym, void *h, const char *n) { char b[512]; snprintf(b, sizeof b, "_%s", n); void *r = bare_lookup(b); if (!r) r = (void *)hostFor(b); if (!r) lastError = "symbol not found"; return r; }
F(void *, getsectiondata, const void *h, const char *g, const char *s, unsigned long *n) { return bare_section(h, g, s, n); } F(void *, getsectbynamefromheader_64, const void *h, const char *g, const char *s) { const char *c = (const char *)h + 32; for (uint32_t i = 0, n = ((uint32_t *)h)[4]; i < n; i++, c += ((uint32_t *)c)[1]) if (*(uint32_t *)c == 0x19) for (uint32_t k = 0; k < *(uint32_t *)(c + 64); k++) { const char *x = c + 72 + 80 * k; if (!strncmp(x, s, 16) && !strncmp(x + 16, g, 16)) return (void *)x; } return 0; } F(void *, getsectdatafromheader_64, const void *h, const char *g, const char *s, u64 *n) { unsigned long z; void *r = bare_section(h, g, s, &z); *n = z; return r; } F(void *, getsegmentdata, const void *h, const char *g, unsigned long *n) { char *tramp = bare_lookup("__objc_blockTrampolineImpl"); const char *where = tramp ? g_dyld_image_header_containing_address(tramp) : 0; if (where && where == h && !strcmp(g, "__TEXT")) { size_t page = (char *)bare_lookup("__objc_blockTrampolineImpl_stret") - tramp; *n = 3 * page; return tramp - page; }  /* the runtime copies this: a page of header, two of code */
    const char *c = (const char *)h + 32; for (uint32_t i = 0, k = ((uint32_t *)h)[4]; i < k; i++, c += ((uint32_t *)c)[1]) if (*(uint32_t *)c == 0x19 && !strncmp(c + 8, g, 16)) { *n = *(u64 *)(c + 32); return *(void **)(c + 24); } *n = 0; return 0; } F(void *, getsegbyname, const char *g) { const char *h = bare_image_head(bare_image_count() - 1), *c = h + 32; for (uint32_t i = 0, k = ((uint32_t *)h)[4]; i < k; i++, c += ((uint32_t *)c)[1]) if (!strncmp(c + 8, g, 16)) return (void *)c; return 0; }
F(int *, _NSGetArgc, void) { return &gc; } F(char ***, _NSGetArgv, void) { return &gv; } F(char ***, _NSGetEnviron, void) { return &environ; } F(void *, _NSGetMachExecuteHeader, void) { return bare_image_head(bare_image_count() - 1); } F(int, _NSGetExecutablePath, char *b, uint32_t *n) { if (*n <= strlen(program)) { *n = strlen(program) + 1; return -1; } strcpy(b, program); return 0; } F(const char **, _NSGetProgname, void) { return &d___progname; }
static void (*mapped)(unsigned, const char *const[], const void *const[]), (*ready)(const char *, const void *); FN("__dyld_objc_notify_register", void, dyld_objc, void *m, void *i, void *u) { mapped = m; ready = i; int n = bare_image_count(); const char *p[n]; const void *h[n]; for (int k = 0; k < n; k++) { p[k] = g_dyld_name(n - 1 - k); h[k] = bare_image_head(n - 1 - k); } mapped(n, p, h); /* as dyld: the program first, what the others stand on last. The runtime goes through them backwards, so that the program's categories win */ } void bare_image_ready(const char *n, const void *h) { if (ready) ready(n, h); }
F(int, sysctlbyname, const char *n, void *o, size_t *l, void *a, size_t b) { long v; const char *s = 0; if (!strcmp(n, "hw.ncpu") || !strcmp(n, "hw.activecpu") || !strcmp(n, "hw.logicalcpu") || !strcmp(n, "hw.physicalcpu") || !strcmp(n, "hw.logicalcpu_max")) v = sysconf(_SC_NPROCESSORS_ONLN); else if (!strcmp(n, "hw.memsize")) v = sysconf(_SC_PHYS_PAGES) * 4096; else if (!strcmp(n, "kern.osrelease")) s = "27.3.0"; else if (!strcmp(n, "kern.osversion")) s = "26D60"; else if (!strcmp(n, "kern.osproductversion")) s = "27.3.1"; else if (!strcmp(n, "hw.model")) s = "MacBookPro16,1"; else { errno = ENOENT; return -1; } size_t k = s ? strlen(s) + 1 : *l < 8 && o ? *l : 8; if (o) memcpy(o, s ? (void *)s : (void *)&v, k < *l ? k : *l); *l = k; return 0; }
F(int, sysctl, int *m, unsigned c, void *o, size_t *l, void *a, size_t b) { if (m[0] == 6 && (m[1] == 3 || m[1] == 25)) return g_sysctlbyname("hw.ncpu", o, l, 0, 0); if (m[0] == 6 && m[1] == 24) return g_sysctlbyname("hw.memsize", o, l, 0, 0); if (m[0] == 1 && m[1] == 2) return g_sysctlbyname("kern.osrelease", o, l, 0, 0); if (m[0] == 1 && m[1] == 65) return g_sysctlbyname("kern.osversion", o, l, 0, 0); if (m[0] == 1 && m[1] == 14 && o) { memset(o, 0, *l); return 0; } errno = ENOENT; return -1; }
F(int, gethostuuid, uint8_t *u, void *t) { memset(u, 7, 16); return 0; } F(int, unw_init_local, void *a, void *b) { return -1; } F(int, unw_step, void *a) { return 0; } F(int, unw_get_reg, void *a, int r, void *v) { return -1; } F(int, unw_get_proc_info, void *a, void *i) { return -1; } F(int, unw_getcontext, void *a) { return -1; }
void bare_start(int argc, char **argv) {
    onceMake(); gc = argc; gv = argv; root = getenv("BARE_ROOT"); if (root && !*root) root = 0; for (int i = 0; i < 2; i++) { const char *f = getenv(i ? "TREE" : "WORK"); if (f && *f == '/' && f[1]) chosen[i] = strdup(f); } { char at[8]; if (root && getcwd(at, 8) && !strcmp(at, "/")) chdir(root); } const char *e = getenv("BARE_PROGRAM"); snprintf(program, sizeof program, "%s", e ?: "/Users/bare/work-calls/calls"); snprintf(applePath, sizeof applePath, "executable_path=%s", program); setvbuf(stdout, 0, _IOLBF, 0); d___stderrp = stderr; d___stdoutp = stdout; d___stdinp = stdin; pthread_cond_init(&tide, 0); g_pthread_main_thread_np(); threadBegins();
    for (int i = 0; i < 256; i++) { runes.type[i] = i < 128 ? kindOf(i) : 0; runes.lower[i] = i < 128 ? tolower(i) : i; runes.upper[i] = i < 128 ? toupper(i) : i; } memcpy(runes.magic, "RuneMagA", 8); setenv("NSUnbufferedIO", "YES", 0);
    if (!setlocale(LC_CTYPE, "C.UTF-8")) setlocale(LC_CTYPE, "");
}
F(int, mbtowc_l, wchar_t *w, const char *s, size_t n, void *l) { return mbtowc(w, s, n); } F(int, wctomb_l, char *s, wchar_t w, void *l) { return wctomb(s, w); } F(size_t, mbstowcs_l, wchar_t *w, const char *s, size_t n, void *l) { return mbstowcs(w, s, n); } F(void *, localeconv_l, void *l) { return localeconv(); } F(int, ___mb_cur_max, void) { return MB_CUR_MAX; } F(int, ___mb_cur_max_l, void *l) { return MB_CUR_MAX; }
F(uint32_t, notify_register_check, const char *n, int *t) { static int k = 1; *t = k++; return 0; } F(uint32_t, notify_register_dispatch, const char *n, int *t, void *q, void *b) { return g_notify_register_check(n, t); } F(uint32_t, notify_post, const char *n) { return 0; } F(uint32_t, notify_cancel, int t) { return 0; } F(uint32_t, notify_set_state, int t, u64 s) { return 0; } F(uint32_t, notify_get_state, int t, u64 *s) { *s = 0; return 0; } F(uint32_t, notify_check, int t, int *c) { *c = 0; return 0; }
F(int, proc_pidpath, int p, char *b, uint32_t n) { if (p != getpid()) return 0; snprintf(b, n, "%s", program); return strlen(b); } F(int, proc_listallpids, int *b, int n) { if (b && n >= 4) { *b = getpid(); return 1; } return 1; } F(int, proc_pidinfo, int p, int f, u64 a, void *b, int n) { return 0; } F(void *, xpc_endpoint_create, void *c) { return X(14); }
F(int, select, int n, void *r, void *w, void *e, void *t) { return syscall(SYS_select, n, r, w, e, t); } ENTRY("_select$DARWIN_EXTSN", g_select); F(int, __darwin_check_fd_set_overflow, int n, const void *s, int u) { return 1; }
F(char **, backtrace_symbols, void *const *at, int n) { char **r = malloc(n * 8 + n * 400), *s = (char *)(r + n);
    for (int i = 0; i < n; i++, s += 400) { unsigned long o; int m = -1; const char *f = bare_where(at[i], &o, &m), *b = m >= 0 ? bare_image_name(m) : 0; Dl_info d; r[i] = s; if (b && strrchr(b, '/')) b = strrchr(b, '/') + 1;
        if (f) snprintf(s, 400, "%-4d%-35s 0x%016lx %s + %lu", i, b ?: "?", (unsigned long)at[i], f + (*f == '_'), o); else snprintf(s, 400, "%-4d%-35s 0x%016lx %s + 0", i, "libdyld.dylib", (unsigned long)at[i], dladdr(at[i], &d) && d.dli_sname ? d.dli_sname : "start"); } return r; }

// ---- other programs ----
struct act { int kind, a, b, mode; char *path; struct act *next; }; struct acts { struct act *first, **last; }; struct attr { short flags; int group; };
static int act(struct acts **s, int kind, int a, int b, const char *p, int mode) { struct act *x = calloc(1, sizeof *x); *x = (struct act){kind, a, b, mode, p ? strdup(p) : 0, 0}; *(*s)->last = x; (*s)->last = &x->next; return 0; }
F(int, posix_spawn_file_actions_init, struct acts **s) { *s = calloc(1, sizeof **s); (*s)->last = &(*s)->first; return 0; } F(int, posix_spawn_file_actions_destroy, struct acts **s) { free(*s); return 0; }
F(int, posix_spawn_file_actions_adddup2, struct acts **s, int a, int b) { return act(s, 1, a, b, 0, 0); } F(int, posix_spawn_file_actions_addclose, struct acts **s, int a) { return act(s, 2, a, 0, 0, 0); } F(int, posix_spawn_file_actions_addopen, struct acts **s, int a, const char *p, int f, uint16_t m) { return act(s, 3, a, f, p, m); }
F(int, posix_spawn_file_actions_addinherit_np, struct acts **s, int a) { return act(s, 4, a, 0, 0, 0); } F(int, posix_spawn_file_actions_addchdir_np, struct acts **s, const char *p) { return act(s, 5, 0, 0, p, 0); } F(int, posix_spawn_file_actions_addfchdir_np, struct acts **s, int f) { return act(s, 6, f, 0, 0, 0); }
F(int, posix_spawnattr_init, struct attr **a) { *a = calloc(1, sizeof **a); return 0; } F(int, posix_spawnattr_destroy, struct attr **a) { free(*a); return 0; } F(int, posix_spawnattr_setflags, struct attr **a, short f) { (*a)->flags = f; return 0; } F(int, posix_spawnattr_getflags, struct attr **a, short *f) { *f = (*a)->flags; return 0; } F(int, posix_spawnattr_setpgroup, struct attr **a, int g) { (*a)->group = g; return 0; }
F(int, posix_spawnattr_setsigmask, void *a, void *m) { return 0; } F(int, posix_spawnattr_setsigdefault, void *a, void *m) { return 0; } F(int, posix_spawnattr_setbinpref_np, void *a, size_t n, int *c, size_t *o) { if (o) *o = n; return 0; } F(int, posix_spawnattr_set_qos_class_np, void *a, int q) { return 0; } F(int, responsibility_spawnattrs_setdisclaim, void *a, int d) { return 0; } F(int, posix_spawnattr_setmacpolicyinfo_np, void *a, const char *n, void *d, size_t s) { return 0; }
static int start(int *pid, const char *p, struct acts **s, struct attr **a, char *const *v, char *const *e) {
    int tell[2]; if (pipe2(tell, O_CLOEXEC)) return errno; int f = a && *a ? (*a)->flags : 0; pid_t c = f & 0x40 ? 0 : fork(); if (c < 0) return errno;
    if (!c) { if (f & 2) setpgid(0, (*a)->group); char keep[1024] = {1, 1, 1};
        for (struct act *x = s && *s ? (*s)->first : 0; x; x = x->next) { char b_[4096]; int r = 0; if (x->kind == 1) { if (x->a == x->b) r = fcntl(x->a, F_SETFD, 0); else r = dup2(x->a, x->b); keep[x->b & 1023] = 1; } else if (x->kind == 2) { close(x->a); keep[x->a & 1023] = 0; } else if (x->kind == 3) { int o = open(way(x->path, b_), openFlags(x->b), x->mode); r = o; if (o >= 0 && o != x->a) { r = dup2(o, x->a); close(o); } keep[x->a & 1023] = 1; } else if (x->kind == 4) { fcntl(x->a, F_SETFD, 0); keep[x->a & 1023] = 1; } else r = x->kind == 5 ? chdir(way(x->path, b_)) : fchdir(x->a); if (r < 0) goto bad; }
        if (f & 0x4000) for (int i = 0; i < 1024; i++) if (!keep[i] && i != tell[1]) close(i);
        { char b_[4096]; execve(way(p, b_), v, e ?: environ); } bad: { int x = errno; if (write(tell[1], &x, 4) < 0) { } if (f & 0x40) { close(tell[0]); close(tell[1]); return x; } _exit(127); } }
    close(tell[1]); int x = 0; if (read(tell[0], &x, 4) != 4) x = 0; close(tell[0]); if (x) { waitpid(c, 0, 0); return toGuest(x); } if (pid) *pid = c; return 0; }
F(int, posix_spawn, int *pid, const char *p, struct acts **s, struct attr **a, char *const *v, char *const *e) { return start(pid, p, s, a, v, e); }
F(int, posix_spawnp, int *pid, const char *p, struct acts **s, struct attr **a, char *const *v, char *const *e) { char b[4096]; if (!strchr(p, '/')) { const char *w = getenv("PATH") ?: "/usr/bin:/bin"; while (*w) { size_t n = strcspn(w, ":"); snprintf(b, sizeof b, "%.*s/%s", (int)n, w, p); if (!access(b, X_OK)) { p = b; break; } w += n + (w[n] == ':'); } } return start(pid, p, s, a, v, e); }
F(int, execve, const char *p, char *const *v, char *const *e) { WAY(p); return execve(p, v, e); } F(int, execv, const char *p, char *const *v) { WAY(p); return execve(p, v, environ); }

// ---- a walk over a folder ----
static __thread int (*walker)(const char *, const struct gstat *, int, void *); static int walk(const char *p, const struct stat *s, int f, struct FTW *w) { static const int kind[] = {0, 1, 2, 4, 5, 3, 6}; struct gstat g; memset(&g, 0, sizeof g); struct stat c = *s; st(0, &c, &g); size_t n = root && !strncmp(p, root, strlen(root)) ? strlen(root) : 0; struct FTW h = {w->base - (int)n, w->level}; return walker(p + n, &g, f < 7 ? kind[f] : f, &h); }
FN("_nftw$INODE64", int, nftw64_, const char *p, void *f, int n, int w) { WAY(p); int was = (w & 3) | (w & 4 ? FTW_DEPTH : 0) | (w & 8 ? FTW_CHDIR : 0); walker = f; return nftw(p, walk, n, was); }

// ---- names of a newer ICU, and of the C++ library ----
static int sameLanguage(const char *a, const char *b, size_t n) { for (size_t i = 0; i < n; i++) if ((a[i] == '-' ? '_' : tolower(a[i])) != (b[i] == '-' ? '_' : tolower(b[i]))) return 0; return !b[n]; }
F(int, ualoc_localizationsToUse, const char *const *want, int wants, const char *const *have, int haves, const char **use, int most, int *status) {  /* each wanted language, its parents, and the names that Chinese and Norwegian go by */
    int n = 0; for (int i = 0; i < wants && !n; i++) { const char *w = want[i]; static const char *other[][2] = {{"zh_Hans", "zh_CN"}, {"zh_CN", "zh_Hans"}, {"zh_Hant", "zh_TW"}, {"zh_TW", "zh_Hant"}, {"zh_HK", "zh_Hant"}, {"zh_SG", "zh_Hans"}, {"nb", "no"}, {"no", "nb"}, {"he", "iw"}, {"id", "in"}, {"pt", "pt_BR"}, {"pt_BR", "pt"}, {"en_AU", "en_GB"}, {"en_NZ", "en_GB"}, {"en_IN", "en_GB"}, {"es_MX", "es_419"}};
        for (size_t l = strlen(w); l; ) { for (int pass = 0; pass < 2; pass++) for (int k = 0; k < (pass ? 16 : 1); k++) { const char *x = w; size_t m = l; if (pass) { if (!sameLanguage(w, other[k][0], l)) continue; x = other[k][1]; m = strlen(x); } for (int j = 0; j < haves && n < most; j++) if (strlen(have[j]) == m && sameLanguage(x, have[j], m)) { int had = 0; for (int q = 0; q < n; q++) had |= use[q] == have[j]; if (!had) use[n++] = have[j]; } }
            while (l && w[l - 1] != '-' && w[l - 1] != '_') l--; if (l) l--; } }
    return n; }
F(void, _ZNSt3__15mutex4lockEv, void *m) { g_pthread_mutex_lock(m); } F(void, _ZNSt3__15mutex6unlockEv, void *m) { g_pthread_mutex_unlock(m); } F(void, _ZNSt3__15mutexD1Ev, void *m) { }
F(size_t, _ZNSt3__112__next_primeEm, size_t n) { if (n < 3) return n < 1 ? 0 : 2; for (n |= 1;; n += 2) { size_t d = 3; for (; d * d <= n; d += 2) if (n % d == 0) break; if (d * d > n) return n; } }

// ---- the rest of XPC's boxes ----
F(void, xpc_dictionary_set_data, struct xpc *d, const char *k, const void *b, size_t n) { setIn(d, k, (struct xpc *)g_xpc_data_create(b, n)); } F(void, xpc_dictionary_set_double, struct xpc *d, const char *k, double v) { struct xpc *x = X(11); x->d = v; setIn(d, k, x); } F(void, xpc_dictionary_set_date, struct xpc *d, const char *k, int64_t v) { struct xpc *x = X(10); x->i = v; setIn(d, k, x); }
F(const void *, xpc_dictionary_get_data, struct xpc *d, const char *k, size_t *n) { struct xpc *x = g_xpc_dictionary_get_value(d, k); if (n) *n = x ? g_xpc_data_get_length(x) : 0; return x ? g_xpc_data_get_bytes_ptr(x) : 0; } F(double, xpc_dictionary_get_double, struct xpc *d, const char *k) { struct xpc *x = g_xpc_dictionary_get_value(d, k); return x ? x->d : 0; }
F(void *, xpc_dictionary_get_dictionary, struct xpc *d, const char *k) { struct xpc *x = g_xpc_dictionary_get_value(d, k); return x && x->type == &xpcTypes[3] ? x : 0; } F(void *, xpc_dictionary_get_array, struct xpc *d, const char *k) { struct xpc *x = g_xpc_dictionary_get_value(d, k); return x && x->type == &xpcTypes[4] ? x : 0; }
static void setAt(struct xpc *a, size_t i, struct xpc *v) { if (i >= a->n) g_xpc_array_append_value(a, v); else a->v[i] = v; } F(void, xpc_array_set_value, struct xpc *a, size_t i, struct xpc *v) { setAt(a, i, v); } F(void, xpc_array_set_string, struct xpc *a, size_t i, const char *s) { setAt(a, i, (struct xpc *)g_xpc_string_create(s)); } F(void, xpc_array_set_int64, struct xpc *a, size_t i, int64_t v) { struct xpc *x = X(6); x->i = v; setAt(a, i, x); }
F(void, xpc_array_set_uint64, struct xpc *a, size_t i, u64 v) { struct xpc *x = X(7); x->i = v; setAt(a, i, x); } F(void, xpc_array_set_bool, struct xpc *a, size_t i, bool v) { struct xpc *x = X(8); x->i = v; setAt(a, i, x); } F(void, xpc_array_set_data, struct xpc *a, size_t i, const void *b, size_t n) { setAt(a, i, (struct xpc *)g_xpc_data_create(b, n)); }
F(const char *, xpc_array_get_string, struct xpc *a, size_t i) { return i < a->n && a->v[i]->type == &xpcTypes[5] ? a->v[i]->s : 0; } F(int64_t, xpc_array_get_int64, struct xpc *a, size_t i) { return i < a->n ? a->v[i]->i : 0; } ENTRY("_xpc_array_get_uint64", g_xpc_array_get_int64); F(bool, xpc_array_get_bool, struct xpc *a, size_t i) { return i < a->n && a->v[i]->i; }
F(const void *, xpc_array_get_data, struct xpc *a, size_t i, size_t *n) { struct xpc *x = i < a->n ? a->v[i] : 0; if (n) *n = x ? g_xpc_data_get_length(x) : 0; return x ? g_xpc_data_get_bytes_ptr(x) : 0; }
struct once { long done; void *at; }; F(void *, _os_alloc_once, struct once *s, size_t n, void (*f)(void *)) { static pthread_mutex_t l = PTHREAD_RECURSIVE_MUTEX_INITIALIZER_NP; pthread_mutex_lock(&l); if (!s->at) { s->at = calloc(1, n < 16 ? 16 : n); if (f) f(s->at); s->done = ~0l; } pthread_mutex_unlock(&l); return s->at; }
F(void *, xpc_connection_create_from_endpoint, void *e) { return g_xpc_connection_create(0, 0); }
struct sorter { void *with; int (*f)(void *, const void *, const void *); }; static int sorts(const void *a, const void *b, void *s) { struct sorter *x = s; return x->f(x->with, a, b); }
F(void, qsort_r, void *b, size_t n, size_t z, void *with, void *f) { struct sorter s = {with, f}; qsort_r(b, n, z, sorts, &s); }  /* macOS has these arguments the other way round */

// ---- the door that Darling's libraries have to the host's ----
static void *hostOpen(const char *n) { void *h = dlopen(n, RTLD_LAZY | RTLD_GLOBAL); if (!h && n) { char b[300]; static const char *newer[] = {".8", ".6", ".16", ".7", ".5", ".1", ".0", 0}; for (const char **v = newer; !h && *v; v++) { const char *e = strstr(n, ".so"); if (!e) break; snprintf(b, sizeof b, "%.*s.so%s", (int)(e - n), n, *v); h = dlopen(b, RTLD_LAZY | RTLD_GLOBAL); } } return h; }
static void *hostOpenOrEnd(const char *n) { void *h = hostOpen(n); if (!h) { fprintf(stderr, "bare: this computer has no %s\n", n); abort(); } return h; } static void *hostSymOrEnd(void *h, const char *n) { void *p = dlsym(h, n); if (!p) { fprintf(stderr, "bare: this computer has no %s\n", n); abort(); } return p; } static int hostErrno(void) { return errno; } static void hostExit(int c) { exit(c); } static int noFork(void) { return fork(); } static int none(void) { return -1; } static int freeNo(void *p) { return 0; } static int unknown(const void *a, size_t n) { return -1; } static void noop(void) { } static void *zero(void) { return 0; }
static void *hostDoors[64] = {hostOpen, dlclose, dlsym, dlerror, none, none, zero, hostOpenOrEnd, dlclose, hostSymOrEnd, hostErrno, none, none, none, none, none, none, none, none, hostExit, malloc, free, realloc, sysconf, zero, none, noop, noop, none, none, noop, noFork, none, noop, freeNo, 0, unknown}; D(void *, _elfcalls, hostDoors);
struct once d__os_alloc_once_table[128]; ENTRY("__os_alloc_once_table", d__os_alloc_once_table);
#include "apps.c"

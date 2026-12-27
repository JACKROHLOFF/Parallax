/* Just enough of macOS for pkill.c and sysmon.c to be built and run on Linux: kinfo_proc from /proc, and the few values of libxpc. For the test only. */
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
#include <sys/time.h>
#include <limits.h>
#include <stdlib.h>
#include <sys/file.h>
#define __APPLE__ 1
#define __RCSID(x)
#define __FBSDID(x)
#define __unused
#ifndef __dead2
#define __dead2
#endif
struct extern_proc { int p_pid, p_flag; char p_comm[17]; struct timeval p_starttime; };
struct eproc { struct { uid_t cr_uid; } e_ucred; struct { uid_t p_ruid; gid_t p_rgid; } e_pcred; pid_t e_ppid, e_pgid; dev_t e_tdev; };
struct kinfo_proc { struct extern_proc kp_proc; struct eproc kp_eproc; };
enum { P_SYSTEM = 0x200, P_CONTROLT = 2, PROC_FLAG_SYSTEM = 1, PROC_FLAG_CONTROLT = 0x80 };
enum { CTL_KERN = 1, KERN_PROC = 14, KERN_PROC_ALL = 0, KERN_PROCARGS2 = 49, KERN_ARGMAX = 8 };
int sysctl(int *mib, unsigned n, void *old, size_t *size, void *new, size_t newsize);
typedef struct value *xpc_object_t;
#define XPC_ARRAY_APPEND ((size_t) -1)
xpc_object_t xpc_array_create(void *, size_t); void xpc_array_set_string(xpc_object_t, size_t, const char *); size_t xpc_array_get_count(xpc_object_t); const char *xpc_array_get_string(xpc_object_t, size_t);
bool xpc_array_apply(xpc_object_t, bool (^)(size_t, xpc_object_t)); void xpc_release(xpc_object_t); xpc_object_t xpc_string_create(const char *); const char *xpc_string_get_string_ptr(xpc_object_t);
xpc_object_t xpc_date_create(int64_t); int64_t xpc_date_get_value(xpc_object_t); xpc_object_t xpc_uint64_create(uint64_t); uint64_t xpc_uint64_get_value(xpc_object_t);
typedef int *dispatch_semaphore_t;
#define DISPATCH_TIME_FOREVER 0
#define dispatch_semaphore_create(n) ((int *) 0)
#define dispatch_semaphore_signal(s) ((void) (s))
#define dispatch_semaphore_wait(s, t) ((void) (s)) /* sysmon.c calls the handler before it returns */
#define dispatch_release(s) ((void) (s))
#define os_assert(x) ((void) (x))
void *_Block_copy(const void *); void _Block_release(const void *);
#define Block_copy(b) ((__typeof__(b)) _Block_copy((const void *) (b)))
extern const char *const sys_signame[];
#include <signal.h>
#undef NSIG
#define NSIG 16
const char *getprogname(void);

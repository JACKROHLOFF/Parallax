// darwintest.h: the words in which Apple's open-source tests (xnu, libc, libpthread, libmalloc, libnotify) say what macOS does. Apple never published the library behind them, so nobody outside could run these tests.
// This one was written from the way the open tests use the words, and from nothing else. dt.c is its other half, run.py builds and runs.
#ifndef DARWINTEST_H
#define DARWINTEST_H
#include <TargetConditionals.h>
#include <errno.h>
#include <assert.h>
#include <dispatch/dispatch.h>
#include <limits.h>
#include <mach/mach.h>
#include <mach/mach_error.h>
#include <mach/mach_time.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/cdefs.h>
#include <sys/param.h>
#include <sys/qos.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <sys/types.h>
#include <unistd.h>
#if !defined(__OBJC__) && !defined(YES)
#define YES 1
#define NO 0
#endif
#ifdef __cplusplus
extern "C" {
#endif

struct dt_about { int enabled, timeout, asroot, bootargs, expectfail, ignored; const char *env, *variable, *job; long value; int equal; };
typedef struct dt_test {
	const char *name, *what; void (*run)(int, char *const *);
	int helper;
	struct dt_about about;
	struct dt_test *next;
} dt_test;
void dt_register(dt_test *t);
void dt_global(struct dt_about a);
extern __thread int dt_flags;  // what holds for the next check alone
enum { DT_QUIET = 1, DT_ERRNO = 2, DT_MAYFAIL = 4, DT_EXPECTFAIL = 8 };
extern int dt_result;  // of the last check
extern const char *dt_name;
// ok: did it hold? must: the test ends here if not. how: what was compared, with both sides
void dt_check(int ok, int must, int err, const char *how, const char *file, int line, const char *format, ...) __printflike(7, 8);
void dt_log(const char *kind, const char *format, ...) __printflike(2, 3);
void dt_skip(const char *format, ...) __printflike(1, 2) __dead2;
void dt_end(void) __dead2;
void dt_atend(void (*f)(void));
const char *dt_how(const char *l, const char *op, const char *r, const void *a, size_t na, int ka, const void *b, size_t nb, int kb);

#ifdef __cplusplus
#define DT_KEEP(n, x) auto n = (x)
#else
#define DT_KEEP(n, x) __typeof__(0 ? (x) : (x)) n = (x)  // not __auto_type: a part of a word (a bit field) can't be kept with that
#endif
#define DT_CAT_(a, b) a##b
#define DT_CAT(a, b) DT_CAT_(a, b)
#define DT_UNUSED __attribute__((unused))

// ---- tests
#define DT_DECL(name_, help_, what_, ...) \
	static void DT_CAT(dt_run_, name_)(int argc, char *const *argv); \
	__attribute__((constructor)) static void DT_CAT(dt_reg_, name_)(void) { \
		static dt_test t; t.name = #name_; t.what = what_; t.run = DT_CAT(dt_run_, name_); t.helper = help_; \
		struct dt_about a = { .enabled = 1, ##__VA_ARGS__ }; t.about = a; dt_register(&t); } \
	static void DT_CAT(dt_run_, name_)(int argc DT_UNUSED, char *const *argv DT_UNUSED)
#define T_DECL(name, what, ...) DT_DECL(name, 0, what, ##__VA_ARGS__)
#define T_HELPER_DECL(name, what, ...) DT_DECL(name, 1, what, ##__VA_ARGS__)
#define T_DECL_REF(name, other, what, ...) static void DT_CAT(dt_run_, other)(int, char *const *); DT_DECL(name, 0, what, ##__VA_ARGS__) { DT_CAT(dt_run_, other)(argc, argv); }
#define T_GLOBAL_META(...) __attribute__((constructor(101))) static void DT_CAT(dt_global_, __COUNTER__)(void) { struct dt_about a = { .enabled = 1, ##__VA_ARGS__ }; dt_global(a); }
#define T_NAME dt_name
#define DT_TEST_RETURN void

// what is said about a test. Most of it is for Apple's own machines
#define T_META(...) .ignored = 1
#define T_META_ENABLED(x) .enabled = (x)
#define T_META_TIMEOUT(x) .timeout = (int)(x)
#define T_META_ASROOT(x) .asroot = (x) ? 1 : -1
#define T_META_ENVVAR(x) .env = x
#define T_META_BOOTARGS_SET(x) .bootargs = 1
#define T_META_EXPECTFAIL(...) .expectfail = 1
#define T_META_REQUIRES_SYSCTL_EQ(n, v) .variable = n, .value = v, .equal = 1
#define T_META_REQUIRES_SYSCTL_NE(n, v) .variable = n, .value = v, .equal = 0
#define T_META_LAUNCHD_PLIST(x) .job = x
#define T_META_NAMESPACE(...) T_META()
#define T_META_CHECK_LEAKS(...) T_META()
#define T_META_RUN_CONCURRENTLY(...) T_META()
#define T_META_ALL_VALID_ARCHS(...) T_META()
#define T_META_LTEPHASE(...) T_META()
#define T_META_IGNORECRASHES(...) T_META()
#define T_META_SYSCTL_INT(...) T_META()
#define T_META_TYPE_PERF T_META()
#define T_META_TAG_PERF T_META()
#define T_META_TAG_VM_PREFERRED T_META()
#define T_META_TAG_VM_NOT_ELIGIBLE T_META()
#define T_META_EASYPERF(...) T_META()
#define T_META_EASYPERF_ARGS(...) T_META()
#define T_META_RADAR_COMPONENT_NAME(...) T_META()
#define T_META_RADAR_COMPONENT_VERSION(...) T_META()
#define T_META_OWNER(...) T_META()
#define T_META_REQUIRES_REBOOT(...) T_META()
#define T_META_REQUIRES_OS_VARIANT(...) T_META()
#define T_META_REQUIRES_OS_VARIANT_NOT(...) T_META()
#define T_META_REQUIRE_OS_VARIANT(...) T_META()
#define T_META_REQUIRE_NOT_VIRTUALIZED T_META()
#define T_META_MAYFAIL(...) T_META()

// ---- on the way
#define T_QUIET do { dt_flags |= DT_QUIET; } while (0)
#define T_WITH_ERRNO do { dt_flags |= DT_ERRNO; } while (0)
#define T_MAYFAIL do { dt_flags |= DT_MAYFAIL; } while (0)
#define T_MAYFAIL_WITH_REASON(...) T_MAYFAIL
#define T_MAYFAIL_WITH_RADAR(...) T_MAYFAIL
#define T_EXPECTFAIL do { dt_flags |= DT_EXPECTFAIL; } while (0)
#define T_EXPECTFAIL_WITH_REASON(...) T_EXPECTFAIL
#define T_EXPECTFAIL_WITH_RADAR(...) T_EXPECTFAIL
#define T_LOG(...) dt_log("LOG", __VA_ARGS__)
#define T_PERF(name, value, unit, ...) dt_log("PERF", "%s %f %s", name, (double)(value), unit)
#define T_SETUPBEGIN dt_log("LOG", "setup")
#define T_SETUPEND dt_log("LOG", "setup done")
#define T_SKIP(...) dt_skip(__VA_ARGS__)
#define T_END dt_end()
#define T_ATEND(f) dt_atend(f)
#define T_PASS(...) dt_check(1, 0, 0, "", __FILE__, __LINE__, __VA_ARGS__)
#define T_FAIL(...) dt_check(0, 0, errno, "", __FILE__, __LINE__, __VA_ARGS__)
#define T_ASSERT_FAIL(...) dt_check(0, 1, errno, "", __FILE__, __LINE__, __VA_ARGS__)
#define T_RESULT dt_result
#define T_RESULT_PASS 1
#define T_RESULT_FAIL 2
#define T_RESULT_SKIP 3

// ---- checks. Each side is worked out once
#ifdef __cplusplus
}
template <class T> static inline const void *dt_at(const T &x) { return (const void *)&reinterpret_cast<const char &>(x); }
#define DT_AT(x) dt_at(x)
extern "C" {
#else
#define DT_AT(x) ((const void *)&(x))
#endif
#define DT_KIND(x) (__builtin_classify_type(x) == 8 ? 'd' : __builtin_classify_type(x) == 5 ? 'p' : 'i')
#define DT_COMPARE(must, l, op, r, ...) ({ DT_KEEP(dt_l, l); DT_KEEP(dt_r, r); int dt_e = errno; \
	dt_check(dt_l op dt_r, must, dt_e, dt_how(#l, #op, #r, DT_AT(dt_l), sizeof dt_l, DT_KIND(dt_l), DT_AT(dt_r), sizeof dt_r, DT_KIND(dt_r)), __FILE__, __LINE__, __VA_ARGS__); })
#define DT_TYPED(must, type, l, op, r, ...) ({ type dt_l = (type)(l); type dt_r = (type)(r); int dt_e = errno; \
	dt_check(dt_l op dt_r, must, dt_e, dt_how(#l, #op, #r, DT_AT(dt_l), sizeof dt_l, DT_KIND(dt_l), DT_AT(dt_r), sizeof dt_r, DT_KIND(dt_r)), __FILE__, __LINE__, __VA_ARGS__); })
#define DT_STRINGS(must, l, op, r, ...) ({ const char *dt_l = (l), *dt_r = (r); int dt_e = errno; \
	dt_check((dt_l && dt_r ? strcmp(dt_l, dt_r) : dt_l != dt_r) op 0, must, dt_e, dt_how(#l, #op, #r, dt_l, 0, 's', dt_r, 0, 's'), __FILE__, __LINE__, __VA_ARGS__); })
#define DT_ONE(must, x, test, ...) ({ DT_KEEP(dt_l, x); int dt_e = errno; dt_check((test), must, dt_e, dt_how(#x, "", #test, DT_AT(dt_l), sizeof dt_l, DT_KIND(dt_l), 0, 0, 0), __FILE__, __LINE__, __VA_ARGS__); })
// what a system call gives back: the reason of a failure stands in errno, or is the answer itself
#define DT_POSIX(must, x, test, ...) ({ DT_KEEP(dt_l, x); int dt_e = errno; if ((long)dt_l > 0) dt_e = (int)dt_l; if (!(test)) dt_flags |= DT_ERRNO; dt_check((test), must, dt_e, dt_how(#x, "", #test, DT_AT(dt_l), sizeof dt_l, DT_KIND(dt_l), 0, 0, 0), __FILE__, __LINE__, __VA_ARGS__); })
#define DT_POSIX_ERROR(must, x, err, ...) ({ DT_KEEP(dt_l, x); int dt_e = errno, dt_w = (err); dt_flags |= DT_ERRNO; dt_check((long)dt_l == -1 && dt_e == dt_w, must, dt_e, dt_how(#x, "should fail with", #err, DT_AT(dt_l), sizeof dt_l, DT_KIND(dt_l), &dt_w, 4, 'i'), __FILE__, __LINE__, __VA_ARGS__); })
const char *dt_mach(const char *l, const char *r, long a, long b);
#define DT_MACH(must, x, want, ...) ({ long dt_l = (long)(int)(x), dt_r = (long)(int)(want); dt_check(dt_l == dt_r, must, 0, dt_mach(#x, #want, dt_l, dt_r), __FILE__, __LINE__, __VA_ARGS__); })

#define T_ASSERT_EQ(l, r, ...) DT_COMPARE(1, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE(l, r, ...) DT_COMPARE(1, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT(l, r, ...) DT_COMPARE(1, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE(l, r, ...) DT_COMPARE(1, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT(l, r, ...) DT_COMPARE(1, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE(l, r, ...) DT_COMPARE(1, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ(l, r, ...) DT_COMPARE(0, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE(l, r, ...) DT_COMPARE(0, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT(l, r, ...) DT_COMPARE(0, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE(l, r, ...) DT_COMPARE(0, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT(l, r, ...) DT_COMPARE(0, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE(l, r, ...) DT_COMPARE(0, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_INT(l, r, ...) DT_TYPED(1, int, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_INT(l, r, ...) DT_TYPED(1, int, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_INT(l, r, ...) DT_TYPED(1, int, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_INT(l, r, ...) DT_TYPED(1, int, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_INT(l, r, ...) DT_TYPED(1, int, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_INT(l, r, ...) DT_TYPED(1, int, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_UINT(l, r, ...) DT_TYPED(1, unsigned, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_UINT(l, r, ...) DT_TYPED(1, unsigned, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_UINT(l, r, ...) DT_TYPED(1, unsigned, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_UINT(l, r, ...) DT_TYPED(1, unsigned, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_UINT(l, r, ...) DT_TYPED(1, unsigned, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_UINT(l, r, ...) DT_TYPED(1, unsigned, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_LONG(l, r, ...) DT_TYPED(1, long, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_LONG(l, r, ...) DT_TYPED(1, long, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_LONG(l, r, ...) DT_TYPED(1, long, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_LONG(l, r, ...) DT_TYPED(1, long, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_LONG(l, r, ...) DT_TYPED(1, long, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_LONG(l, r, ...) DT_TYPED(1, long, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_ULONG(l, r, ...) DT_TYPED(1, unsigned long, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_LLONG(l, r, ...) DT_TYPED(1, long long, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_LLONG(l, r, ...) DT_TYPED(1, long long, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_LLONG(l, r, ...) DT_TYPED(1, long long, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_LLONG(l, r, ...) DT_TYPED(1, long long, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_LLONG(l, r, ...) DT_TYPED(1, long long, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_LLONG(l, r, ...) DT_TYPED(1, long long, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_ULLONG(l, r, ...) DT_TYPED(1, unsigned long long, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_SHORT(l, r, ...) DT_TYPED(1, short, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_SHORT(l, r, ...) DT_TYPED(1, short, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_SHORT(l, r, ...) DT_TYPED(1, short, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_SHORT(l, r, ...) DT_TYPED(1, short, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_SHORT(l, r, ...) DT_TYPED(1, short, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_SHORT(l, r, ...) DT_TYPED(1, short, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_USHORT(l, r, ...) DT_TYPED(1, unsigned short, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_CHAR(l, r, ...) DT_TYPED(1, char, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_CHAR(l, r, ...) DT_TYPED(1, char, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_CHAR(l, r, ...) DT_TYPED(1, char, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_CHAR(l, r, ...) DT_TYPED(1, char, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_CHAR(l, r, ...) DT_TYPED(1, char, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_CHAR(l, r, ...) DT_TYPED(1, char, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_UCHAR(l, r, ...) DT_TYPED(1, unsigned char, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_FLOAT(l, r, ...) DT_TYPED(1, float, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_FLOAT(l, r, ...) DT_TYPED(1, float, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_FLOAT(l, r, ...) DT_TYPED(1, float, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_FLOAT(l, r, ...) DT_TYPED(1, float, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_FLOAT(l, r, ...) DT_TYPED(1, float, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_FLOAT(l, r, ...) DT_TYPED(1, float, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_DOUBLE(l, r, ...) DT_TYPED(1, double, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_DOUBLE(l, r, ...) DT_TYPED(1, double, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_DOUBLE(l, r, ...) DT_TYPED(1, double, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_DOUBLE(l, r, ...) DT_TYPED(1, double, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_DOUBLE(l, r, ...) DT_TYPED(1, double, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_DOUBLE(l, r, ...) DT_TYPED(1, double, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_PTR(l, r, ...) DT_TYPED(1, const void *, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_PTR(l, r, ...) DT_TYPED(1, const void *, l, !=, r, __VA_ARGS__)
#define T_ASSERT_GT_PTR(l, r, ...) DT_TYPED(1, const void *, l, >, r, __VA_ARGS__)
#define T_ASSERT_GE_PTR(l, r, ...) DT_TYPED(1, const void *, l, >=, r, __VA_ARGS__)
#define T_ASSERT_LT_PTR(l, r, ...) DT_TYPED(1, const void *, l, <, r, __VA_ARGS__)
#define T_ASSERT_LE_PTR(l, r, ...) DT_TYPED(1, const void *, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_INT(l, r, ...) DT_TYPED(0, int, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_INT(l, r, ...) DT_TYPED(0, int, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_INT(l, r, ...) DT_TYPED(0, int, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_INT(l, r, ...) DT_TYPED(0, int, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_INT(l, r, ...) DT_TYPED(0, int, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_INT(l, r, ...) DT_TYPED(0, int, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_UINT(l, r, ...) DT_TYPED(0, unsigned, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_UINT(l, r, ...) DT_TYPED(0, unsigned, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_UINT(l, r, ...) DT_TYPED(0, unsigned, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_UINT(l, r, ...) DT_TYPED(0, unsigned, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_UINT(l, r, ...) DT_TYPED(0, unsigned, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_UINT(l, r, ...) DT_TYPED(0, unsigned, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_LONG(l, r, ...) DT_TYPED(0, long, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_LONG(l, r, ...) DT_TYPED(0, long, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_LONG(l, r, ...) DT_TYPED(0, long, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_LONG(l, r, ...) DT_TYPED(0, long, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_LONG(l, r, ...) DT_TYPED(0, long, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_LONG(l, r, ...) DT_TYPED(0, long, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_ULONG(l, r, ...) DT_TYPED(0, unsigned long, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_LLONG(l, r, ...) DT_TYPED(0, long long, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_LLONG(l, r, ...) DT_TYPED(0, long long, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_LLONG(l, r, ...) DT_TYPED(0, long long, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_LLONG(l, r, ...) DT_TYPED(0, long long, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_LLONG(l, r, ...) DT_TYPED(0, long long, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_LLONG(l, r, ...) DT_TYPED(0, long long, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_ULLONG(l, r, ...) DT_TYPED(0, unsigned long long, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_SHORT(l, r, ...) DT_TYPED(0, short, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_SHORT(l, r, ...) DT_TYPED(0, short, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_SHORT(l, r, ...) DT_TYPED(0, short, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_SHORT(l, r, ...) DT_TYPED(0, short, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_SHORT(l, r, ...) DT_TYPED(0, short, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_SHORT(l, r, ...) DT_TYPED(0, short, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_USHORT(l, r, ...) DT_TYPED(0, unsigned short, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_CHAR(l, r, ...) DT_TYPED(0, char, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_CHAR(l, r, ...) DT_TYPED(0, char, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_CHAR(l, r, ...) DT_TYPED(0, char, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_CHAR(l, r, ...) DT_TYPED(0, char, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_CHAR(l, r, ...) DT_TYPED(0, char, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_CHAR(l, r, ...) DT_TYPED(0, char, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_UCHAR(l, r, ...) DT_TYPED(0, unsigned char, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_FLOAT(l, r, ...) DT_TYPED(0, float, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_FLOAT(l, r, ...) DT_TYPED(0, float, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_FLOAT(l, r, ...) DT_TYPED(0, float, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_FLOAT(l, r, ...) DT_TYPED(0, float, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_FLOAT(l, r, ...) DT_TYPED(0, float, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_FLOAT(l, r, ...) DT_TYPED(0, float, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_DOUBLE(l, r, ...) DT_TYPED(0, double, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_DOUBLE(l, r, ...) DT_TYPED(0, double, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_DOUBLE(l, r, ...) DT_TYPED(0, double, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_DOUBLE(l, r, ...) DT_TYPED(0, double, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_DOUBLE(l, r, ...) DT_TYPED(0, double, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_DOUBLE(l, r, ...) DT_TYPED(0, double, l, <=, r, __VA_ARGS__)
#define T_EXPECT_EQ_PTR(l, r, ...) DT_TYPED(0, const void *, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_PTR(l, r, ...) DT_TYPED(0, const void *, l, !=, r, __VA_ARGS__)
#define T_EXPECT_GT_PTR(l, r, ...) DT_TYPED(0, const void *, l, >, r, __VA_ARGS__)
#define T_EXPECT_GE_PTR(l, r, ...) DT_TYPED(0, const void *, l, >=, r, __VA_ARGS__)
#define T_EXPECT_LT_PTR(l, r, ...) DT_TYPED(0, const void *, l, <, r, __VA_ARGS__)
#define T_EXPECT_LE_PTR(l, r, ...) DT_TYPED(0, const void *, l, <=, r, __VA_ARGS__)
#define T_ASSERT_EQ_STR(l, r, ...) DT_STRINGS(1, l, ==, r, __VA_ARGS__)
#define T_ASSERT_NE_STR(l, r, ...) DT_STRINGS(1, l, !=, r, __VA_ARGS__)
#define T_EXPECT_EQ_STR(l, r, ...) DT_STRINGS(0, l, ==, r, __VA_ARGS__)
#define T_EXPECT_NE_STR(l, r, ...) DT_STRINGS(0, l, !=, r, __VA_ARGS__)
#define T_ASSERT_TRUE(x, ...) DT_ONE(1, !!(x), dt_l, __VA_ARGS__)
#define T_ASSERT_FALSE(x, ...) DT_ONE(1, !!(x), !dt_l, __VA_ARGS__)
#define T_EXPECT_TRUE(x, ...) DT_ONE(0, !!(x), dt_l, __VA_ARGS__)
#define T_EXPECT_FALSE(x, ...) DT_ONE(0, !!(x), !dt_l, __VA_ARGS__)
#define T_ASSERT_NULL(x, ...) DT_ONE(1, x, !dt_l, __VA_ARGS__)
#define T_ASSERT_NOTNULL(x, ...) DT_ONE(1, x, !!dt_l, __VA_ARGS__)
#define T_EXPECT_NULL(x, ...) DT_ONE(0, x, !dt_l, __VA_ARGS__)
#define T_EXPECT_NOTNULL(x, ...) DT_ONE(0, x, !!dt_l, __VA_ARGS__)
#define T_ASSERT_BITS_SET(x, bits, ...) DT_ONE(1, x, (dt_l & (bits)) == (bits), __VA_ARGS__)
#define T_EXPECT_BITS_SET(x, bits, ...) DT_ONE(0, x, (dt_l & (bits)) == (bits), __VA_ARGS__)
#define T_ASSERT_BITS_NOTSET(x, bits, ...) DT_ONE(1, x, !(dt_l & (bits)), __VA_ARGS__)
#define T_EXPECT_BITS_NOTSET(x, bits, ...) DT_ONE(0, x, !(dt_l & (bits)), __VA_ARGS__)
#define T_ASSERT_POSIX_SUCCESS(x, ...) DT_POSIX(1, x, (long)dt_l >= 0, __VA_ARGS__)
#define T_EXPECT_POSIX_SUCCESS(x, ...) DT_POSIX(0, x, (long)dt_l >= 0, __VA_ARGS__)
#define T_ASSERT_POSIX_ZERO(x, ...) DT_POSIX(1, x, dt_l == 0, __VA_ARGS__)
#define T_EXPECT_POSIX_ZERO(x, ...) DT_POSIX(0, x, dt_l == 0, __VA_ARGS__)
#define T_ASSERT_POSIX_NOTNULL(x, ...) DT_POSIX(1, x, !!dt_l, __VA_ARGS__)
#define T_EXPECT_POSIX_NOTNULL(x, ...) DT_POSIX(0, x, !!dt_l, __VA_ARGS__)
#define T_ASSERT_POSIX_FAILURE(x, err, ...) DT_POSIX_ERROR(1, x, err, __VA_ARGS__)
#define T_EXPECT_POSIX_FAILURE(x, err, ...) DT_POSIX_ERROR(0, x, err, __VA_ARGS__)
#define T_ASSERT_POSIX_ERROR(x, err, ...) DT_POSIX_ERROR(1, x, err, __VA_ARGS__)
#define T_EXPECT_POSIX_ERROR(x, err, ...) DT_POSIX_ERROR(0, x, err, __VA_ARGS__)
#define T_ASSERT_MACH_SUCCESS(x, ...) DT_MACH(1, x, KERN_SUCCESS, __VA_ARGS__)
#define T_EXPECT_MACH_SUCCESS(x, ...) DT_MACH(0, x, KERN_SUCCESS, __VA_ARGS__)
#define T_ASSERT_MACH_ERROR(x, err, ...) DT_MACH(1, x, err, __VA_ARGS__)
#define T_EXPECT_MACH_ERROR(x, err, ...) DT_MACH(0, x, err, __VA_ARGS__)
#define T_ASSERT_EFFECTIVE_QOS_EQ(want, ...) DT_TYPED(1, unsigned, qos_class_self(), ==, want, __VA_ARGS__)
#define T_EXPECT_EFFECTIVE_QOS_EQ(want, ...) DT_TYPED(0, unsigned, qos_class_self(), ==, want, __VA_ARGS__)
#ifdef __cplusplus
}
#endif
#include <darwintest_utils.h>
#endif

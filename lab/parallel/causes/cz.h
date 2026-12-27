// cz.h: what the changed copy of Darling's source (sites.py) calls. Every place that a repair could touch is a "site" with a number. Nothing happens until one site is switched on for one child process:
// then that one condition, statement, constant, returned value or method answers otherwise, without compiling anything again.
#ifndef CZ_H
#define CZ_H
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned cz_on; extern int cz_how; extern long long cz_whole; extern double cz_real; extern unsigned char *cz_seen;
void cz_mark(unsigned id);
struct cz_frame { unsigned id; int n; const char *types; void **a; void *self; };
int cz_enter(struct cz_frame *f, void *r); void cz_leave(struct cz_frame *f); void cz_value(char type, void *at); void *cz_object(unsigned id, const void *o);
static inline __attribute__((always_inline, unused)) int cz_v(unsigned id) { if (__builtin_expect(cz_seen != 0, 0)) cz_mark(id); return __builtin_expect(cz_on == id, 0) ? cz_how : 0; }
static inline __attribute__((unused)) int cz_b(unsigned id, int c) { int v = cz_v(id); return v == 1 ? 1 : v == 2 ? 0 : v == 3 ? !c : c; }
static inline __attribute__((unused)) long long cz_i(unsigned id, long long x) { return cz_v(id) ? cz_whole : x; }
static inline __attribute__((unused)) double cz_d(unsigned id, double x) { return cz_v(id) ? cz_real : x; }
static inline __attribute__((unused)) double cz_f(unsigned id, double (*f)(double), double x) { int v = cz_v(id); return v == 1 ? x : v == 2 ? __builtin_floor(x) : v == 3 ? __builtin_ceil(x) : v == 4 ? __builtin_round(x) : f(x); }
#ifdef __cplusplus
}
#endif
// a value of a known kind, on its way out of a method or into a variable
#define CZR(id, k, T, ...) ({ T cz_x = (__VA_ARGS__); if (cz_v(id)) cz_value(k, &cz_x); cz_x; })
// a comparison: 1 <  2 <=  3 >  4 >=  5 ==  6 !=
#define CZC(id, x, op, y) ({ __typeof__(x) cz_x = x; __typeof__(y) cz_y = y; int cz_k = cz_v(id); cz_k == 0 ? (cz_x op cz_y) : cz_k == 1 ? cz_x < cz_y : cz_k == 2 ? cz_x <= cz_y : cz_k == 3 ? cz_x > cz_y : cz_k == 4 ? cz_x >= cz_y : cz_k == 5 ? cz_x == cz_y : cz_x != cz_y; })
#endif

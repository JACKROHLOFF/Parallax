// Runs names with 64-bit integers, and routines that LAPACK's header leaves out, beside the engine's own.
#include <complex.h>
#undef I
#include <dlfcn.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "elfcalls.h"

static void *lapack, *blas;
static void *open_(const char *name) { return lapack; }
static void *sym(void *library, const char *name) { void *f = dlsym(lapack, name); return f ? f : dlsym(blas, name); }
static struct elf_calls calls = {open_, sym};
struct elf_calls *_elfcalls = &calls;

static int wrong, right;
static void check(int ok, const char *what) { if (ok) right++; else { wrong++; printf("WRONG: %s\n", what); } }
static int near(const double *a, const double *b, long n) { for (long i = 0; i < n; i++) if (!(fabs(a[i] - b[i]) <= 1e-9 * (1 + fabs(b[i])))) return 0; return 1; }
static void fill(double *a, long n) { for (long i = 0; i < n; i++) a[i] = (rand() % 2001 - 1000) / 250.0; }
#define WIDE(R, N, ...) extern R w_##N(__VA_ARGS__) __asm__(#N "$NEWLAPACK$ILP64")
#define OLD(N) ((void (*)())sym(NULL, #N "_"))
typedef long L;

WIDE(void, dgesv, L *, L *, double *, L *, L *, double *, L *, L *);
WIDE(void, dgetrf, L *, L *, double *, L *, L *, L *);
WIDE(void, dgeev, char *, char *, L *, double *, L *, double *, double *, double *, L *, double *, L *, double *, L *, L *);
WIDE(void, dsyevd, char *, char *, L *, double *, L *, double *, double *, L *, L *, L *, L *);
WIDE(void, dsyevr, char *, char *, char *, L *, double *, L *, double *, double *, L *, L *, double *, L *, double *, double *, L *, L *, double *, L *, L *, L *, L *);
WIDE(void, dgesdd, char *, L *, L *, double *, L *, double *, double *, L *, double *, L *, double *, L *, L *, L *);
WIDE(void, dgelsd, L *, L *, L *, double *, L *, double *, L *, double *, double *, L *, double *, L *, L *, L *);
WIDE(void, dgeqp3, L *, L *, double *, L *, L *, double *, double *, L *, L *);
WIDE(void, zgetrf, L *, L *, double *, L *, L *, L *);
WIDE(void, dcopy, L *, double *, L *, double *, L *);
WIDE(L, idamax, L *, double *, L *);
WIDE(double, ddot, L *, double *, L *, double *, L *);
WIDE(void, zdotc, double *, L *, double *, L *, double *, L *);
extern int dlartg_(double *, double *, double *, double *, double *), dlamrg_(int *, int *, double *, int *, int *, int *), dgebd2_(int *, int *, double *, int *, double *, double *, double *, double *, double *, int *);
extern void w_zladiv(double *, double *, double *) __asm__("zladiv$NEWLAPACK");
extern double slapy2_(float *, float *);

static int same(L *a, int *b, L n) { for (L i = 0; i < n; i++) if (a[i] != b[i]) return 0; return 1; }
#define COPY(TO, FROM, N) double *TO = malloc((N) * 8); memcpy(TO, FROM, (N) * 8)
#define NEW(T, N) calloc((N) > 0 ? (N) : 1, sizeof(T))

static void round_(L m, L n)
{
    int m_ = m, n_ = n, i, one = 1, ask = -1; L I = 77, O = 1, Q = -1, mn = m < n ? m : n, big = 200 * (m + n) + 6000; int big_ = big;
    double *a = malloc(m * n * 16), *s = malloc(n * n * 16); fill(a, 2 * m * n); fill(s, 2 * n * n);
    double *work = NEW(double, 2 * big), *work2 = NEW(double, 2 * big); L *p = NEW(L, m + n); int *p2 = NEW(int, m + n), *q2 = NEW(int, big); L *q = NEW(L, big);
    char say[80]; sprintf(say, "%ldx%ld", m, n);
#define SAY(N) (sprintf(say, N " %ldx%ld", m, n), say)
    { COPY(x, s, n * n); COPY(y, s, n * n); COPY(b, a, n); COPY(c, a, n); w_dgesv(&n, &O, x, &n, p, b, &n, &I); OLD(dgesv)(&n_, &one, y, &n_, p2, c, &n_, &i); check(I == i && same(p, p2, n) && near(b, c, n), SAY("dgesv")); free(x); free(y); free(b); free(c); }
    { COPY(x, a, m * n); COPY(y, a, m * n); w_dgetrf(&m, &n, x, &m, p, &I); OLD(dgetrf)(&m_, &n_, y, &m_, p2, &i); check(I == i && same(p, p2, mn) && near(x, y, m * n), SAY("dgetrf")); free(x); free(y); }
    { COPY(x, a, 2 * m * n); COPY(y, a, 2 * m * n); w_zgetrf(&m, &n, x, &m, p, &I); OLD(zgetrf)(&m_, &n_, y, &m_, p2, &i); check(I == i && same(p, p2, mn) && near(x, y, 2 * m * n), SAY("zgetrf")); free(x); free(y); }
    { COPY(x, s, n * n); COPY(y, s, n * n); double *w = NEW(double, 4 * n), *v = NEW(double, n * n), *v2 = NEW(double, n * n); w_dgeev("N", "V", &n, x, &n, w, w + n, NULL, &O, v, &n, work, &big, &I); OLD(dgeev)("N", "V", &n_, y, &n_, w + 2 * n, w + 3 * n, NULL, &one, v2, &n_, work, &big_, &i, 1L, 1L); check(I == i && near(w, w + 2 * n, 2 * n) && near(v, v2, n * n), SAY("dgeev")); free(x); free(y); free(w); free(v); free(v2); }
    { COPY(x, s, n * n); COPY(y, s, n * n); double *w = NEW(double, n), *w2 = NEW(double, n); double z = 0, z2 = 0; L iz = 5; int iz2 = 5;
      w_dsyevd("V", "L", &n, x, &n, w, &z, &Q, &iz, &Q, &I); OLD(dsyevd)("V", "L", &n_, y, &n_, w2, &z2, &ask, &iz2, &ask, &i, 1L, 1L); check(I == i && iz == iz2 && z == z2, SAY("dsyevd asked for its workspace"));
      L iw = iz; q = realloc(q, (iw + big) * sizeof(L)); w_dsyevd("V", "L", &n, x, &n, w, work, &big, q, &iw, &I); OLD(dsyevd)("V", "L", &n_, y, &n_, w2, work, &big_, q2 = realloc(q2, (iz2 + big) * 4), &iz2, &i, 1L, 1L);
      if (n <= 40) check(I == i && near(w, w2, n) && near(x, y, n * n), SAY("dsyevd")); free(x); free(y); free(w); free(w2); }
    { COPY(x, s, n * n); COPY(y, s, n * n); double *w = NEW(double, n), *w2 = NEW(double, n), *v = NEW(double, n * n), *v2 = NEW(double, n * n), zero = 0; L found = -9, lo = 1, hi = n; int found2 = -9, lo2 = 1, hi2 = n; L *iz = NEW(L, 2 * n); int *iz2 = NEW(int, 2 * n);
      w_dsyevr("V", "A", "U", &n, x, &n, &zero, &zero, &lo, &hi, &zero, &found, w, v, &n, iz, work, &big, q, &big, &I); OLD(dsyevr)("V", "A", "U", &n_, y, &n_, &zero, &zero, &lo2, &hi2, &zero, &found2, w2, v2, &n_, iz2, work, &big_, q2, &big_, &i, 1L, 1L, 1L);
      check(I == i && found == n && found2 == n && same(iz, iz2, 2 * n) && near(w, w2, n) && near(v, v2, n * n), SAY("dsyevr")); free(x); free(y); free(w); free(w2); free(v); free(v2); free(iz); free(iz2); }
    { COPY(x, a, m * n); COPY(y, a, m * n); double *w = NEW(double, mn), *w2 = NEW(double, mn), *u = NEW(double, m * m), *u2 = NEW(double, m * m), *v = NEW(double, n * n), *v2 = NEW(double, n * n), z = 0; L size;
      w_dgesdd("A", &m, &n, x, &m, w, u, &m, v, &n, &z, &Q, NULL, &I); check(I == 0 && z >= 1, SAY("dgesdd asked for its workspace, without a place for whole numbers")); size = z; double *k = NEW(double, size); int size_ = size;
      w_dgesdd("A", &m, &n, x, &m, w, u, &m, v, &n, k, &size, q, &I); OLD(dgesdd)("A", &m_, &n_, y, &m_, w2, u2, &m_, v2, &n_, k, &size_, q2, &i, 1L); check(I == i && near(w, w2, mn) && near(u, u2, m * m) && near(v, v2, n * n), SAY("dgesdd")); free(k); free(x); free(y); free(w); free(w2); free(u); free(u2); free(v); free(v2); }
    { L l = m > n ? m : n; int l_ = l; COPY(x, a, m * n); COPY(y, a, m * n); double *b = NEW(double, l), *c = NEW(double, l), *w = NEW(double, mn), *w2 = NEW(double, mn), z = 0, small = -1; fill(b, m); memcpy(c, b, m * 8); L rank = -1, iz = 5; int rank2 = -1, iz2 = 5;
      w_dgelsd(&m, &n, &O, x, &m, b, &l, w, &small, &rank, &z, &Q, &iz, &I); OLD(dgelsd)(&m_, &n_, &one, y, &m_, c, &l_, w2, &small, &rank2, &z, &ask, &iz2, &i); check(I == i && iz == iz2, SAY("dgelsd asked for its workspace")); L size = z; int size_ = size; double *k = NEW(double, size); L *kk = NEW(L, iz);
      w_dgelsd(&m, &n, &O, x, &m, b, &l, w, &small, &rank, k, &size, kk, &I); int *kk2 = NEW(int, iz); OLD(dgelsd)(&m_, &n_, &one, y, &m_, c, &l_, w2, &small, &rank2, k, &size_, kk2, &i); check(I == i && rank == rank2 && near(b, c, n) && near(w, w2, mn), SAY("dgelsd")); free(k); free(kk); free(kk2); free(x); free(y); free(b); free(c); free(w); free(w2); }
    { COPY(x, a, m * n); COPY(y, a, m * n); double *t = NEW(double, mn), *t2 = NEW(double, mn); for (L j = 0; j < n; j++) p[j] = p2[j] = j % 3 == 1; w_dgeqp3(&m, &n, x, &m, p, t, work, &big, &I); OLD(dgeqp3)(&m_, &n_, y, &m_, p2, t2, work, &big_, &i); check(I == i && same(p, p2, n) && near(x, y, m * n), SAY("dgeqp3")); free(x); free(y); free(t); free(t2); }
    { L nn = m * n, two = 2, half = nn / 2 ? nn / 2 : 1; int half_ = half, step = 2; double r[2]; double *x = NEW(double, nn); w_dcopy(&nn, a, &O, x, &O); check(near(x, a, nn), SAY("dcopy"));
      L steps = nn > 1 ? 2 : 1; int steps_ = steps; check(w_idamax(&half, a, &steps) == ((int (*)())sym(NULL, "idamax_"))(&half_, a, &steps_), SAY("idamax")); double want = 0; for (L j = 0; j < half; j++) want += a[j * steps] * a[j]; double got = w_ddot(&half, a, &steps, a, &O); check(near(&got, &want, 1), SAY("ddot"));
      w_zdotc(r, &nn, a, &O, a, &O); double _Complex sum = 0; for (L j = 0; j < nn; j++) { double _Complex e = a[2 * j] + a[2 * j + 1] * _Complex_I; sum += conj(e) * e; } double w[2] = {creal(sum), cimag(sum)}; check(near(r, w, 2), SAY("zdotc")); free(x); }
    { COPY(x, a, m * n); COPY(y, a, m * n); double *d = NEW(double, 8 * (m + n)), *e = NEW(double, 8 * (m + n)); L st = m + n;
      if (m >= n) { dgebd2_(&m_, &n_, x, &m_, d, d + st, d + 2 * st, d + 3 * st, work, &i); int i2; OLD(dgebd2)(&m_, &n_, y, &m_, e, e + st, e + 2 * st, e + 3 * st, work, &i2); check(i == i2 && near(x, y, m * n) && near(d, e, 4 * st), SAY("dgebd2")); } free(x); free(y); free(d); free(e); }
    free(a); free(s); free(work); free(work2); free(p); free(p2); free(q); free(q2);
}

int main(void)
{
    if (!(blas = dlopen("libblas.so.3", RTLD_NOW | RTLD_GLOBAL)) || !(lapack = dlopen("liblapack.so.3", RTLD_NOW))) { puts("no LAPACK here"); return 2; }
    for (int k = 0; k < 40; k++) round_(1 + rand() % 40, 1 + rand() % 40);
    round_(1, 1); round_(130, 60); round_(60, 130);
    double f = 3, g = 4, c, s, r; dlartg_(&f, &g, &c, &s, &r); check(fabs(c - .6) < 1e-12 && fabs(s - .8) < 1e-12 && fabs(r - 5) < 1e-12, "dlartg");
    double x[2] = {1, 2}, y[2] = {3, -1}, z[2]; w_zladiv(z, x, y); check(fabs(z[0] - .1) < 1e-12 && fabs(z[1] - .7) < 1e-12, "zladiv");
    double list[] = {1, 4, 6, 2, 3, 9}; int three = 3, up = 1, order[6]; dlamrg_(&three, &three, list, &up, &up, order); check(order[0] == 1 && order[1] == 4 && order[2] == 5 && order[3] == 2 && order[4] == 3 && order[5] == 6, "dlamrg");
    float a = 3, b = 4; check(slapy2_(&a, &b) == 5, "slapy2 gives a double under its older name");
    printf("%d right, %d wrong\n", right, wrong); return wrong != 0;
}

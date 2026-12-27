// shake.c: the same heap, but with nothing by accident in it. What malloc hands out is filled with SHAKE's byte, and so are 256 bytes behind every block; a program that reads what it never wrote, or beyond its own block, then answers something else for each byte.
// With SHAKE_FREE=1 what is given back is filled as well: who still reads it there finds nothing left.
//   cc -O2 -shared -fPIC shake.c -o shake.so; SHAKE=64 LD_PRELOAD=shake.so program
#define _GNU_SOURCE
#include <errno.h>
#include <malloc.h>
#include <stdlib.h>
#include <string.h>
extern void __libc_free(void *), *__libc_malloc(size_t), *__libc_calloc(size_t, size_t), *__libc_realloc(void *, size_t), *__libc_memalign(size_t, size_t);
enum { ZONE = 256 };
static int fill = -1, scrub;
static int byte(void) { if (fill < 0) { char *s = 0; extern char **environ; for (char **e = environ; e && *e; e++) { if (!strncmp(*e, "SHAKE=", 6)) s = *e + 6; if (!strncmp(*e, "SHAKE_FREE=1", 12)) scrub = 1; } int n = 0; while (s && *s >= '0' && *s <= '9') n = n * 10 + *s++ - '0'; fill = n & 255; } return fill; }
void *malloc(size_t n) { char *p = n > (size_t)1 << 46 ? 0 : __libc_malloc(n + ZONE); if (!p) { errno = ENOMEM; return 0; } if (n <= 1 << 20) memset(p, byte(), n + ZONE); else memset(p + n, byte(), ZONE); return p; }
void *calloc(size_t a, size_t b) { size_t n; if (__builtin_mul_overflow(a, b, &n) || n > (size_t)1 << 46) { errno = ENOMEM; return 0; } char *p = __libc_calloc(1, n + ZONE); if (p) memset(p + n, byte(), ZONE); return p; }
void *realloc(void *q, size_t n) { if (!q) return malloc(n); if (n > (size_t)1 << 46) { errno = ENOMEM; return 0; } if (!n) { free(q); return 0; } char *p = __libc_realloc(q, n + ZONE); if (p) memset(p + n, byte(), ZONE); return p; }
static void *aligned(size_t a, size_t n) { char *p = n > (size_t)1 << 46 ? 0 : __libc_memalign(a, n + ZONE); if (p) { if (n <= 1 << 20) memset(p, byte(), n + ZONE); else memset(p + n, byte(), ZONE); } return p; }
void *memalign(size_t a, size_t n) { return aligned(a, n); }
void *aligned_alloc(size_t a, size_t n) { return aligned(a, n); }
int posix_memalign(void **out, size_t a, size_t n) { void *p = aligned(a, n); if (!p) return ENOMEM; *out = p; return 0; }
void free(void *p) { if (!p) return; int b = byte(); if (scrub) { size_t n = malloc_usable_size(p); memset(p, b, n < 1 << 16 ? n : 1 << 16); } __libc_free(p); }

// build: -I.. -Wno-everything
// blocks.m: which sizes of memory blocks an operation of soak.m leaves behind:   blocks OPERATION ROUNDS   ->  "note left-block SIZE COUNT"
#define main soak_main
#include "soak.m"
#undef main
#include <malloc/malloc.h>
static long sizes[1 << 16];
static void count(task_t t, void *c, unsigned type, vm_range_t *r, unsigned n) { for (unsigned i = 0; i < n; i++) ((long *)c)[r[i].size / 16 < 65535 ? r[i].size / 16 : 65535]++; }
static kern_return_t peek(task_t t, vm_address_t a, vm_size_t s, void **p) { *p = (void *)a; return 0; }
static void all(long *to) { vm_address_t *z; unsigned n; memset(to, 0, sizeof sizes); if (malloc_get_all_zones(mach_task_self(), peek, &z, &n)) return; for (unsigned i = 0; i < n; i++) { malloc_zone_t *m = (void *)z[i]; if (m->introspect && m->introspect->enumerator) m->introspect->enumerator(mach_task_self(), to, MALLOC_PTR_IN_USE_RANGE_TYPE, z[i], peek, count); } }
int main(int argc, char **argv) { @autoreleasepool {
  op work = [operations() objectForKey:[NSString stringWithUTF8String:argv[1]]]; long rounds = atol(argv[2]); static long before[1 << 16];
  for (int i = 0; i < 200; i++) @autoreleasepool { work(); } usleep(500000); all(before);
  for (long i = 0; i < rounds; i++) @autoreleasepool { work(); } usleep(900000); all(sizes);
  for (int i = 0; i < 65536; i++) if (sizes[i] - before[i] > rounds / 20) note("left-block", "%d bytes: %ld", i * 16, sizes[i] - before[i]);
  END(); return 0; } }

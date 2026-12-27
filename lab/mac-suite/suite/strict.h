// strict.h: part of witness.m. WITNESS_STRICT=N[:SEED]: one in N blocks of memory ends at a forbidden page and is never used again once it is given back. Reading beyond a block and using what was given back
// are luck otherwise: the program goes on with what happens to lie there, or ends somewhere else, in one start of three (Cra, 26 December 2026). Here they end the program where they happen, and the fault says
// "WITNESS strict: 16 bytes beyond a block of 4096 | made by ... " or "in a block that was given back | given back by ...". Another SEED takes other blocks. Not for measuring how an application does: for finding.
// A program may do so itself and live on macOS: who made the block and who read it says whose fault it is. Applications that bring their own allocator (Chromium, Go, Java) leave this one early.
#include <malloc/malloc.h>
enum { SLOT = 10, FRAMES = 7, SLOTS = 1 << 20 };  // pages of a slot: the first and the last are forbidden
static struct block { uint32_t size, state; uintptr_t made[FRAMES], back[FRAMES], pool[FRAMES]; } *blocks;  // state 1: in use, 2: given back
enum { LIVE = 20000 };  // so many at once: each takes two of the 65,530 areas that Linux gives a process
static char *strictRoom; static uint32_t slotNext, strictTurn, strictOf; static int strictLive; static size_t strictPage; static malloc_zone_t strictZone, *zoneBefore;

__attribute__((noinline)) static void callers_(uintptr_t *to, int skip) {
    pthread_t me = pthread_self(); uintptr_t high = (uintptr_t)pthread_get_stackaddr_np(me), low = high - pthread_get_stacksize_np(me), *f = __builtin_frame_address(0); int n = 0;
    while (n < FRAMES && (uintptr_t)f >= low && (uintptr_t)f + 16 <= high && !((uintptr_t)f & 7)) { uintptr_t *up = (uintptr_t *)(f[0] & ~(1ul << 60)); if (skip) skip--; else to[n++] = f[1]; if (up <= f) break; f = up; }
    if (n < FRAMES) to[n] = 0;
}
static bool within(const void *p) { return strictRoom && (const char *)p >= strictRoom && (const char *)p < strictRoom + (size_t)SLOTS * SLOT * strictPage; }
static uint32_t slotOf(const void *p) { return (uint32_t)(((const char *)p - strictRoom) / (SLOT * strictPage)); }
static char *startOf(uint32_t s) { return strictRoom + (size_t)s * SLOT * strictPage + (SLOT - 1) * strictPage - blocks[s].size; }

static void *strictBlock(size_t size) {
    size_t want = (MAX(size, 1) + 15) & ~15ul; if (want > (SLOT - 2) * strictPage || slotNext >= SLOTS) return NULL;
    if (__atomic_add_fetch(&strictTurn, 1, __ATOMIC_RELAXED) % strictOf || strictLive >= LIVE) return NULL;
    uint32_t s = __atomic_fetch_add(&slotNext, 1, __ATOMIC_RELAXED); if (s >= SLOTS) return NULL;
    blocks[s].size = (uint32_t)want; char *at = startOf(s), *page = (char *)((uintptr_t)at & ~(strictPage - 1));
    if (mprotect(page, strictRoom + (size_t)s * SLOT * strictPage + (SLOT - 1) * strictPage - page, PROT_READ | PROT_WRITE)) return NULL;
    callers_(blocks[s].made, 2); blocks[s].state = 1; __atomic_add_fetch(&strictLive, 1, __ATOMIC_RELAXED); return at;
}
// An object that is put into an autorelease pool once too often dies when the pool is emptied, where nobody is to be seen who did it: who put it there last is kept
__attribute__((always_inline)) static inline void strictPooled(const void *p) { if (within(p) && startOf(slotOf(p)) == p) callers_(blocks[slotOf(p)].pool, 1); }
static size_t strictSize(malloc_zone_t *z, const void *p) { if (!within(p)) return zoneBefore->size(zoneBefore, p);  // its own blocks came through here too: who asks this zone gets their size
    uint32_t s = slotOf(p); return blocks[s].state == 1 && startOf(s) == p ? blocks[s].size : 0; }
static void *strictMalloc(malloc_zone_t *z, size_t n) { return strictBlock(n) ?: zoneBefore->malloc(zoneBefore, n); }
static void *strictCalloc(malloc_zone_t *z, size_t n, size_t size) { size_t all; void *p = __builtin_mul_overflow(n, size, &all) ? NULL : strictBlock(all); return p ?: zoneBefore->calloc(zoneBefore, n, size); }
static void *strictValloc(malloc_zone_t *z, size_t n) { return zoneBefore->valloc(zoneBefore, n); }
static void *strictMemalign(malloc_zone_t *z, size_t to, size_t n) { return zoneBefore->memalign(zoneBefore, to, n); }
static void strictFree(malloc_zone_t *z, void *p) {
    if (!within(p)) { if (p) zoneBefore->free(zoneBefore, p); return; }
    uint32_t s = slotOf(p); callers_(blocks[s].back, 2); blocks[s].state = 2; __atomic_sub_fetch(&strictLive, 1, __ATOMIC_RELAXED); char *page = (char *)((uintptr_t)p & ~(strictPage - 1));
    mmap(page, strictRoom + (size_t)s * SLOT * strictPage + (SLOT - 1) * strictPage - page, PROT_NONE, MAP_ANON | MAP_PRIVATE | MAP_FIXED, -1, 0);
}
static void strictFreeSized(malloc_zone_t *z, void *p, size_t n) { strictFree(z, p); }
static void *strictRealloc(malloc_zone_t *z, void *p, size_t n) {
    if (!p) return strictMalloc(z, n); if (!within(p)) return zoneBefore->realloc(zoneBefore, p, n);
    void *r = strictMalloc(z, n); if (r) { memcpy(r, p, MIN(n, (size_t)blocks[slotOf(p)].size)); strictFree(z, p); } return r;
}
static size_t strictGood(malloc_zone_t *z, size_t n) { return zoneBefore->introspect->good_size(zoneBefore, n); }
static kern_return_t strictNone(task_t t, void *c, unsigned k, vm_address_t z, memory_reader_t r, vm_range_recorder_t f) { return 0; }
static boolean_t strictYes(malloc_zone_t *z) { return 1; } static boolean_t strictNo(malloc_zone_t *z) { return 0; } static void strictNothing(malloc_zone_t *z) {}
static void strictStatistics(malloc_zone_t *z, malloc_statistics_t *s) { memset(s, 0, sizeof *s); } static void strictPrint(malloc_zone_t *z, boolean_t v) {} static void strictLog(malloc_zone_t *z, void *p) {}
static malloc_introspection_t strictAbout = {.enumerator = strictNone, .good_size = strictGood, .check = strictYes, .print = strictPrint, .log = strictLog, .force_lock = strictNothing, .force_unlock = strictNothing, .statistics = strictStatistics, .zone_locked = strictNo};

static void strictStart(void) {
    const char *how = getenv("WITNESS_STRICT"); if (!how || (strictOf = (uint32_t)atoi(how)) < 1) return;
    const char *seed = strchr(how, ':'); strictTurn = seed ? (uint32_t)atoi(seed + 1) : 0; strictPage = getpagesize();
    vm_address_t *zones = NULL; unsigned n = 0; malloc_get_all_zones(mach_task_self(), NULL, &zones, &n); if (!n) return;
    blocks = mmap(NULL, sizeof *blocks * (size_t)SLOTS, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE | MAP_NORESERVE, -1, 0); char *room = mmap(NULL, (size_t)SLOTS * SLOT * strictPage, PROT_NONE, MAP_ANON | MAP_PRIVATE | MAP_NORESERVE, -1, 0);
    if (blocks == MAP_FAILED || room == MAP_FAILED) { fprintf(stderr, "WITNESS strict: no room\n"); return; }
    zoneBefore = (malloc_zone_t *)zones[0]; strictRoom = room;
    strictZone = (malloc_zone_t){.size = strictSize, .malloc = strictMalloc, .calloc = strictCalloc, .valloc = strictValloc, .free = strictFree, .realloc = strictRealloc, .zone_name = "strict", .introspect = &strictAbout, .version = 6, .memalign = strictMemalign, .free_definite_size = strictFreeSized};
    malloc_zone_register(&strictZone); malloc_zone_unregister(zoneBefore); malloc_zone_register(zoneBefore);
    fprintf(stderr, "WITNESS strict: one block in %u\n", strictOf);
}

static void strictTell(uintptr_t at) {  // called by fault()
    if (!within((void *)at)) return;
    uint32_t s = slotOf((void *)at); struct block *b = &blocks[s]; char text[200], *start = startOf(s); if (!b->state && s && blocks[s - 1].state) b = &blocks[--s], start = startOf(s);
    if (b->state == 2 && (char *)at >= start && (char *)at < start + b->size) snprintf(text, sizeof text, "WITNESS strict: byte %ld of a block of %u that was given back\n", (long)((char *)at - start), b->size);
    else if (b->state) snprintf(text, sizeof text, "WITNESS strict: %ld bytes %s a block of %u%s\n", (char *)at < start ? (long)(start - (char *)at) : (long)((char *)at - start - b->size), (char *)at < start ? "before" : "beyond", b->size, b->state == 2 ? " that was given back" : "");
    else snprintf(text, sizeof text, "WITNESS strict: in the room of forbidden pages, at no block\n");
    write(2, text, strlen(text));
    for (int i = 0; i < FRAMES && b->made[i]; i++) line("   made by ", b->made[i]);
    if (b->state == 2) for (int i = 0; i < FRAMES && b->back[i]; i++) line("   given back by ", b->back[i]);
    for (int i = 0; i < FRAMES && b->pool[i]; i++) line("   last put into a pool by ", b->pool[i]);
}

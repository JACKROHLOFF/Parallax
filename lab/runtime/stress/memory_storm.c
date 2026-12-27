// Memory from many threads: mmap, munmap, mprotect, vm_remap, copy-on-write over fork, and malloc blocks freed by another
// thread than the one that got them. Each block carries a pattern of its own that nothing else may touch.
#include "watch.h"
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <malloc/malloc.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/wait.h>
#define THREADS 6
static double until; static atomic_ulong maps, remaps, forks, blocks, crossed, protects, faults; static size_t page;
static void fill(void *p, size_t n, unsigned k) { unsigned char *b = p; for (size_t i = 0; i < n; i++) b[i] = (unsigned char)(k + i * 7 + (i >> 8)); }
static long spoiled(const void *p, size_t n, unsigned k) { const unsigned char *b = p; for (size_t i = 0; i < n; i++) if (b[i] != (unsigned char)(k + i * 7 + (i >> 8))) return (long)i; return -1; }
struct block { unsigned key; size_t size; void *data; }; static _Atomic(struct block *) shelf[256];
static void trade(unsigned *r) { // put a block on the shelf, check and free the one that was there
    struct block *b = malloc(sizeof *b); if (!b) return; b->key = rnd(r); b->size = rnd(r) % 20 == 0 ? rnd(r) % 300000 : rnd(r) % 2000; int zero = rnd(r) % 4 == 0; b->data = zero ? calloc(1, b->size + 1) : malloc(b->size + 1);
    if (!b->data) { WRONG("malloc", "%zu", b->size); free(b); return; } if (zero) for (size_t i = 0; i < b->size; i++) if (((char *)b->data)[i]) { WRONG("calloc", "not zero at %zu of %zu", i, b->size); break; }
    if (malloc_size(b->data) < b->size + 1) WRONG("malloc_size", "%zu for %zu", malloc_size(b->data), b->size); fill(b->data, b->size, b->key);
    if (rnd(r) % 8 == 0) { size_t n = rnd(r) % 5000 + 1, keep = n < b->size ? n : b->size; void *q = realloc(b->data, n + 1); if (!q) WRONG("realloc", "%zu", n); else { long at = spoiled(q, keep, b->key); if (at >= 0) WRONG("realloc-data", "byte %ld of %zu", at, keep); b->data = q; b->size = keep; } }
    struct block *old = atomic_exchange(&shelf[rnd(r) % 256], b); blocks++; if (old) { long at = spoiled(old->data, old->size, old->key); if (at >= 0) WRONG("block-of-another-thread", "byte %ld of %zu spoiled", at, old->size); free(old->data); free(old); crossed++; }
}
static void *worker(void *id) {
    unsigned r = 101 * ((unsigned)(uintptr_t)id + 1); int s = sit("start"); mach_port_t self = mach_task_self();
    while (seconds() < until) {
        at(s, "malloc across threads"); for (int i = 0; i < 100; i++) trade(&r);
        at(s, "mmap"); size_t n = page * (rnd(&r) % 40 + 3); unsigned key = rnd(&r); char *m = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0); if (m == MAP_FAILED) { WRONG("mmap", "%s", strerror(errno)); continue; }
        for (size_t i = 0; i < n; i += 511) if (m[i]) { WRONG("mmap-zero", "byte %zu", i); break; } fill(m, n, key); maps++;
        at(s, "mprotect"); if (mprotect(m, page, PROT_READ) || mprotect(m + page, page, PROT_NONE)) WRONG("mprotect", "%s", strerror(errno)); mach_vm_size_t got = 0; char c; kern_return_t k = mach_vm_read_overwrite(self, (mach_vm_address_t)(m + page), 1, (mach_vm_address_t)&c, &got); if (!k) WRONG("read-of-PROT_NONE", "worked"); if (mprotect(m, 2 * page, PROT_READ | PROT_WRITE)) WRONG("mprotect-back", "%s", strerror(errno)); protects++;
        long at_ = spoiled(m, n, key); if (at_ >= 0) WRONG("after-mprotect", "byte %ld", at_);
        at(s, "vm_remap"); mach_vm_address_t a = 0; vm_prot_t cur, max; int copy = rnd(&r) & 1; k = mach_vm_remap(self, &a, n, 0, VM_FLAGS_ANYWHERE, self, (mach_vm_address_t)m, copy, &cur, &max, VM_INHERIT_COPY);
        if (k) WRONG("vm_remap", "0x%x (copy %d)", k, copy); else { remaps++; at_ = spoiled((void *)a, n, key); if (at_ >= 0) WRONG("remapped-data", "byte %ld (copy %d)", at_, copy); m[5] ^= 0x55; int same = ((char *)a)[5] == m[5]; if (same == copy) WRONG("remap-sharing", "copy %d, change seen %d", copy, same); m[5] ^= 0x55; k = mach_vm_deallocate(self, a, n); if (k) WRONG("vm_deallocate", "0x%x", k); }
        if (rnd(&r) % 16 == 0) { at(s, "fork"); pid_t p = fork(); if (p == 0) { int bad_ = spoiled(m, n, key) >= 0; fill(m, n, key + 1); bad_ |= (spoiled(m, n, key + 1) >= 0) << 1; void *q = malloc(5000); if (!q) bad_ |= 4; free(q); _exit(bad_); } if (p < 0) WRONG("fork", "%s", strerror(errno)); else { for (size_t i = 0; i < n; i += page) m[i] = m[i]; int st; at(s, "waitpid"); while (waitpid(p, &st, 0) < 0 && errno == EINTR); if (st) WRONG("copy-in-the-child", "status 0x%x", st); at_ = spoiled(m, n, key); if (at_ >= 0) WRONG("child-wrote-into-the-parent", "byte %ld", at_); forks++; } }
        at(s, "munmap"); size_t half = n / page / 2 * page; if (munmap(m + half, n - half)) WRONG("munmap", "%s", strerror(errno)); at_ = spoiled(m, half, key); if (at_ >= 0) WRONG("after-half-munmap", "byte %ld", at_); if (munmap(m, half)) WRONG("munmap", "%s", strerror(errno));
    }
    rise(s); return NULL;
}
int main(void) {
    watch(); page = (size_t)getpagesize(); until = seconds() + budget(20); pthread_t t[THREADS]; for (long i = 0; i < THREADS; i++) pthread_create(&t[i], NULL, worker, (void *)i); for (int i = 0; i < THREADS; i++) pthread_join(t[i], NULL);
    for (int i = 0; i < 256; i++) if (shelf[i]) { long at_ = spoiled(shelf[i]->data, shelf[i]->size, shelf[i]->key); if (at_ >= 0) WRONG("last-blocks", "byte %ld", at_); free(shelf[i]->data); free(shelf[i]); }
    if (!malloc_zone_check(NULL)) WRONG("malloc_zone_check", "says no"); note("memory", "%lu mappings, %lu remaps, %lu mprotect rounds, %lu forks, %lu blocks of which %lu freed by another thread's hand", maps, remaps, protects, forks, blocks, crossed); return finish("memory-exact");
}

// holders.m: loaded into a Mac program (WATCH=holders with drive.py), it answers who still holds an object: maclab_holders(object, levels) looks through
// all memory of the program for pointers to it, then for pointers to those who have one, and so on, and prints a tree with classes and properties.
// Call it with dlsym(RTLD_DEFAULT, "maclab_holders"). A pointer says that something knows the object, not that it retains it: weak ones show too.
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#include <mach/mach.h>
#include <malloc/malloc.h>
#include <objc/runtime.h>
#include <setjmp.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

enum { MOST_BLOCKS = 4000000, MOST_FOUND = 4000, PER_OBJECT = 40 };
typedef struct { uintptr_t at; size_t size; } Block;
typedef struct { uintptr_t target; uintptr_t holder; size_t offset, size; int isGlobal; } Found;
static Block *blocks;
static size_t blockCount;
static Found *found;
static size_t foundCount;
static char *(*demangle)(const char *, size_t, char *, size_t *, uint32_t);

static void note(task_t task, void *context, unsigned type, vm_range_t *ranges, unsigned count) {
    for (unsigned i = 0; i < count && blockCount < MOST_BLOCKS; i++) blocks[blockCount++] = (Block) {ranges[i].address, ranges[i].size};
}

static kern_return_t readHere(task_t task, vm_address_t address, vm_size_t size, void **memory) {
    *memory = (void *) address;
    return KERN_SUCCESS;
}

static int compareBlocks(const void *a, const void *b) {
    uintptr_t x = ((const Block *) a)->at, y = ((const Block *) b)->at;
    return x < y ? -1 : x > y;
}

static int compareClasses(const void *a, const void *b) {
    uintptr_t x = *(const uintptr_t *) a, y = *(const uintptr_t *) b;
    return x < y ? -1 : x > y;
}

static uintptr_t *classes;
static unsigned classCount;

static Class classOf(uintptr_t at) {
    if (at == 0) return Nil;
    uintptr_t isa = malloc_size((void *) at) >= 8 ? *(uintptr_t *) at & 0x00007ffffffffff8ull : 0;
    return bsearch(&isa, classes, classCount, sizeof *classes, compareClasses) ? (Class) isa : Nil;
}

static const char *plain(const char *name) {
    static char text[8][400];
    static int turn;
    char *to = text[turn = (turn + 1) % 8];
    char *readable = NULL;
    if (demangle && (name[0] == '_' || name[0] == '$')) readable = demangle(name[0] == '_' && name[1] == '$' ? name + 1 : name, strlen(name[0] == '_' && name[1] == '$' ? name + 1 : name), NULL, NULL, 0);
    snprintf(to, 400, "%.390s", readable ? readable : name);
    free(readable);
    return to;
}

static void describe(uintptr_t at, size_t size, size_t offset, char *text, size_t room) {
    Class class = classOf(at);
    if (class) {
        const char *property = NULL;
        for (Class c = class; c && !property; c = class_getSuperclass(c)) {
            unsigned count = 0;
            Ivar *ivars = class_copyIvarList(c, &count);
            ptrdiff_t best = -1;
            for (unsigned i = 0; i < count; i++) {
                ptrdiff_t start = ivar_getOffset(ivars[i]);
                if (start <= (ptrdiff_t) offset && start > best) best = start, property = ivar_getName(ivars[i]);
            }
            free(ivars);
        }
        // A block says which function it calls.
        Dl_info info;
        const char *function = "";
        if (strstr(class_getName(class), "Block__") && size >= 24 && dladdr(*(void **) (at + 16), &info) && info.dli_sname) function = plain(info.dli_sname);
        // Of a Swift closure that was made a block, the function follows the header.
        if (strstr(function, "reabstraction thunk") && size >= 48 && dladdr(*(void **) (at + 32), &info) && info.dli_sname) function = plain(info.dli_sname);
        snprintf(text, room, "%s%s%s, %s +%zu", plain(class_getName(class)), *function ? " that calls " : "", function, property ? property : "?", offset);
        return;
    }
    uintptr_t first = size >= 8 ? *(uintptr_t *) at : 0;
    Dl_info info;
    if (first > 0x100000000ull && dladdr((void *) first, &info) && info.dli_fname) {
        const char *image = strrchr(info.dli_fname, '/');
        snprintf(text, room, "%zu bytes made by %s (%s) +%zu", size, info.dli_sname ? plain(info.dli_sname) : "?", image ? image + 1 : info.dli_fname, offset);
    } else snprintf(text, room, "%zu bytes +%zu, begins with %#lx", size, offset, (long) first);
}

// Memory that the program gave back to the system in the middle of a block can't be read.
static sigjmp_buf unreadable;
static void skip(int number) { siglongjmp(unreadable, 1); }

static void scan(const uintptr_t *targets, size_t targetCount, uintptr_t start, size_t size, uintptr_t holder, int isGlobal) {
    uintptr_t least = targets[0], most = targets[targetCount - 1];
    if (sigsetjmp(unreadable, 0)) return;
    for (size_t i = 0; i + 8 <= size; i += 8) {
        uintptr_t word = *(uintptr_t *) (start + i) & 0x00007ffffffffff8ull;
        if (word < least || word > most) continue;
        if (!bsearch(&word, targets, targetCount, sizeof *targets, compareClasses) || (word == holder)) continue;
        if (foundCount < MOST_FOUND) found[foundCount++] = (Found) {word, isGlobal ? start + i : holder, i, size, isGlobal};
    }
}

static void print(uintptr_t object, int level, int levels, uintptr_t *shown, size_t *shownCount) {
    int count = 0;
    for (size_t i = 0; i < foundCount; i++) {
        Found *f = &found[i];
        if (f->target != object) continue;
        if (++count > PER_OBJECT) { printf("HOLDERS %*s... and more\n", level * 2, ""); return; }
        char text[900];
        if (f->isGlobal) {
            Dl_info info;
            const char *image = dladdr((void *) f->holder, &info) && info.dli_fname ? strrchr(info.dli_fname, '/') : NULL;
            printf("HOLDERS %*s<- global %s (%s)\n", level * 2, "", info.dli_sname ? plain(info.dli_sname) : "?", image ? image + 1 : "?");
            continue;
        }
        describe(f->holder, f->size, f->offset, text, sizeof text);
        int wasShown = 0;
        for (size_t j = 0; j < *shownCount; j++) wasShown |= shown[j] == f->holder;
        printf("HOLDERS %*s<- %#lx %s%s\n", level * 2, "", (long) f->holder, text, wasShown ? " (above)" : "");
        if (wasShown || *shownCount >= MOST_FOUND) continue;
        shown[(*shownCount)++] = f->holder;
        if (level < levels) print(f->holder, level + 1, levels, shown, shownCount);
    }
}

__attribute__((visibility("default"))) void maclab_holders(const void *object, int levels) {
    if (!object) return;
    vm_address_t *zones; unsigned zoneCount = 0;
    if (!blocks) {
        blocks = mmap(NULL, MOST_BLOCKS * sizeof *blocks, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
        found = mmap(NULL, MOST_FOUND * sizeof *found, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
        demangle = dlsym(RTLD_DEFAULT, "swift_demangle");
    }
    free(classes);
    classes = (uintptr_t *) objc_copyClassList(&classCount);
    qsort(classes, classCount, sizeof *classes, compareClasses);
    malloc_get_all_zones(mach_task_self(), readHere, &zones, &zoneCount);
    blockCount = foundCount = 0;
    for (unsigned i = 0; i < zoneCount; i++) {
        malloc_zone_t *zone = (malloc_zone_t *) zones[i];
        if (zone && zone->introspect && zone->introspect->enumerator) zone->introspect->enumerator(mach_task_self(), NULL, MALLOC_PTR_IN_USE_RANGE_TYPE, zones[i], readHere, note);
    }
    qsort(blocks, blockCount, sizeof *blocks, compareBlocks);
    struct sigaction action = {.sa_handler = skip, .sa_flags = SA_NODEFER}, oldBus, oldSegv;
    sigaction(SIGBUS, &action, &oldBus);
    sigaction(SIGSEGV, &action, &oldSegv);
    static uintptr_t targets[MOST_FOUND], seen[MOST_FOUND];
    size_t targetCount = 1, seenCount = 0;
    targets[0] = (uintptr_t) object;
    char text[900];
    describe((uintptr_t) object, malloc_size(object), 0, text, sizeof text);
    printf("HOLDERS of %p %.200s, among %zu blocks, %u classes\n", object, text, blockCount, classCount);
    fflush(stdout);
    for (int level = 0; level < levels && targetCount; level++) {
        qsort(targets, targetCount, sizeof *targets, compareClasses);
        for (size_t i = 0; i < targetCount && seenCount < MOST_FOUND; i++) seen[seenCount++] = targets[i];
        size_t before = foundCount;
        for (size_t i = 0; i < blockCount; i++) scan(targets, targetCount, blocks[i].at, blocks[i].size, blocks[i].at, 0);
        for (uint32_t i = 0; i < _dyld_image_count(); i++) {
            const struct mach_header_64 *header = (const struct mach_header_64 *) _dyld_get_image_header(i);
            if (strstr(_dyld_get_image_name(i), "holders.dylib")) continue;
            for (int s = 0; s < 3; s++) {
                unsigned long size = 0;
                uint8_t *data = getsegmentdata(header, (const char *[]) {"__DATA", "__DATA_DIRTY", "__COMMON"}[s], &size);
                if (data) scan(targets, targetCount, (uintptr_t) data, size, 0, 1);
            }
        }
        targetCount = 0;
        for (size_t i = before; i < foundCount && targetCount < MOST_FOUND; i++) {
            int known = found[i].isGlobal;
            for (size_t j = 0; j < seenCount && !known; j++) known = seen[j] == found[i].holder;
            for (size_t j = 0; j < targetCount && !known; j++) known = targets[j] == found[i].holder;
            if (!known) targets[targetCount++] = found[i].holder;
        }
    }
    sigaction(SIGBUS, &oldBus, NULL);
    sigaction(SIGSEGV, &oldSegv, NULL);
    static uintptr_t shown[MOST_FOUND];
    size_t shownCount = 1;
    shown[0] = (uintptr_t) object;
    print((uintptr_t) object, 1, levels, shown, &shownCount);
    fflush(stdout);
}

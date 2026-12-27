// profile.m: loaded into a Mac program (WATCH=profile with drive.py), it notes the call stack at every tick of processor time the program uses
// and says at the end where the time went: /tmp/profile-PID.txt (functions by themselves, with what they call, and the heaviest calls as a tree) and
// profile-PID.folded (one line per stack, for a flame graph). PROFILE_LEAST: the smallest share in the tree, in percent (default 2).
// It walks the frame pointers, so a function that keeps none is missing between its neighbours.
#include <dlfcn.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/time.h>
#include <sys/ucontext.h>
#include <unistd.h>

enum { DEPTH = 160, MOST = 40000 };
typedef struct { uint32_t count; uint32_t isMain; uintptr_t at[DEPTH]; } Sample;
static Sample *samples;
static volatile int32_t taken;
static pthread_t mainThread;

static void tick(int number, siginfo_t *info, void *context) {
    int32_t index = __sync_fetch_and_add(&taken, 1);
    if (index >= MOST) return;
    Sample *s = &samples[index];
    ucontext_t *u = context;
#if defined(__arm64__)
    uintptr_t pc = u->uc_mcontext->__ss.__pc, fp = u->uc_mcontext->__ss.__fp, sp = u->uc_mcontext->__ss.__sp;
#else
    uintptr_t pc = u->uc_mcontext->__ss.__rip, fp = u->uc_mcontext->__ss.__rbp, sp = u->uc_mcontext->__ss.__rsp;
#endif
    uint32_t n = 0;
    s->at[n++] = pc;
    uintptr_t last = sp;
    while (n < DEPTH && fp > last && fp - last < (8u << 20) && (fp & 7) == 0) {
        uintptr_t *frame = (uintptr_t *) fp;
        if (frame[1] < 0x1000) break;
        s->at[n++] = frame[1] - 1;
        last = fp;
        fp = frame[0];
    }
    s->isMain = pthread_equal(pthread_self(), mainThread);
    s->count = n;
}

// Names, each once: the address of the function's start stands for it.
typedef struct { uintptr_t start; char *name; uint32_t self, total, seen; } Function;
static Function *functions;
static uint32_t functionCount, functionRoom;
static char *(*demangle)(const char *, size_t, char *, size_t *, uint32_t);

static uint32_t functionAt(uintptr_t at) {
    static struct { uintptr_t at; uint32_t function; } recent[65536];
    uint32_t slot = (uint32_t) ((at >> 1) * 2654435761u) >> 16;
    if (recent[slot].at == at) return recent[slot].function;
    Dl_info info;
    uintptr_t start = at & ~(uintptr_t) 0xfff;
    char text[1200];
    if (dladdr((void *) at, &info) && info.dli_sname) {
        start = (uintptr_t) info.dli_saddr;
        char *plain = demangle ? demangle(info.dli_sname, strlen(info.dli_sname), NULL, NULL, 0) : NULL;
        const char *library = info.dli_fname ? strrchr(info.dli_fname, '/') : NULL;
        snprintf(text, sizeof text, "%s`%s", library ? library + 1 : "?", plain ? plain : info.dli_sname);
        free(plain);
    } else if (dladdr((void *) at, &info) && info.dli_fname) {
        const char *library = strrchr(info.dli_fname, '/');
        snprintf(text, sizeof text, "%s`+0x%lx", library ? library + 1 : "?", (unsigned long) (start - (uintptr_t) info.dli_fbase));
    } else
        snprintf(text, sizeof text, "0x%lx", (unsigned long) start);
    uint32_t i = 0;
    while (i < functionCount && functions[i].start != start) i++;
    if (i == functionCount) {
        if (functionCount == functionRoom) functions = realloc(functions, (functionRoom = functionRoom * 2 + 1024) * sizeof(Function));
        for (char *c = text; *c; c++) if (*c == ';' || *c == '\n') *c = ',';
        functions[functionCount++] = (Function) {start, strdup(text), 0, 0, UINT32_MAX};
    }
    recent[slot].at = at; recent[slot].function = i;
    return i;
}

typedef struct Node { uint32_t function, count, self; struct Node *first, *next; } Node;
static Node *child(Node *parent, uint32_t function) {
    for (Node *n = parent->first; n; n = n->next) if (n->function == function) return n;
    Node *n = calloc(1, sizeof *n);
    n->function = function; n->next = parent->first; parent->first = n;
    return n;
}
static void sortNodes(Node *parent) {
    Node *sorted = NULL;
    while (parent->first) {
        Node *n = parent->first, **place = &sorted;
        parent->first = n->next;
        while (*place && (*place)->count >= n->count) place = &(*place)->next;
        n->next = *place; *place = n;
    }
    parent->first = sorted;
}
static void show(FILE *out, Node *parent, int depth, uint32_t all, double least) {
    sortNodes(parent);
    for (Node *n = parent->first; n; n = n->next) {
        if (n->count * 100.0 < least * all) break;
        // A chain without a branch is one line further in for each call, but not deeper on the page.
        fprintf(out, "%5.1f%% %4.1f%% %*s%.300s\n", n->count * 100.0 / all, n->self * 100.0 / all, depth < 60 ? depth : 60, "", functions[n->function].name);
        show(out, n, depth + 1, all, least);
    }
}
static int bySelf(const void *a, const void *b) { return (int) (*(Function **) b)->self - (int) (*(Function **) a)->self; }
static int byTotal(const void *a, const void *b) { return (int) (*(Function **) b)->total - (int) (*(Function **) a)->total; }

static void finish(void) {
    struct itimerval off = {{0, 0}, {0, 0}};
    setitimer(ITIMER_PROF, &off, NULL);
    signal(SIGPROF, SIG_IGN);
    uint32_t all = taken < MOST ? (uint32_t) taken : MOST;
    demangle = dlsym(RTLD_DEFAULT, "swift_demangle");
    const char *share = getenv("PROFILE_LEAST");
    double least = share ? atof(share) : 2;
    char path[100];
    snprintf(path, sizeof path, "/tmp/profile-%d.txt", getpid());
    FILE *out = fopen(path, "w");
    snprintf(path, sizeof path, "/tmp/profile-%d.folded", getpid());
    FILE *folded = fopen(path, "w");
    if (!out || !folded || !all) return;
    Node root = {0};
    for (uint32_t i = 0; i < all; i++) {
        Sample *s = &samples[i];
        if (!s->count) continue;
        Node *node = &root;
        for (uint32_t k = s->count; k-- > 0;) {
            uint32_t f = functionAt(s->at[k]);
            if (functions[f].seen != i) { functions[f].seen = i; functions[f].total++; }
            node = child(node, f);
            node->count++;
            fprintf(folded, "%s%s", k + 1 == s->count ? "" : ";", functions[f].name);
        }
        fprintf(folded, " 1\n");
        node->self++;
        functions[functionAt(s->at[0])].self++;
    }
    fclose(folded);
    Function **order = malloc(functionCount * sizeof *order);
    for (uint32_t i = 0; i < functionCount; i++) order[i] = &functions[i];
    fprintf(out, "%u ticks%s\n\nby themselves\n", all, taken > MOST ? " (more than fit)" : "");
    qsort(order, functionCount, sizeof *order, bySelf);
    for (uint32_t i = 0; i < functionCount && i < 45; i++) fprintf(out, "%5.1f%% %.300s\n", order[i]->self * 100.0 / all, order[i]->name);
    fprintf(out, "\nwith what they call\n");
    qsort(order, functionCount, sizeof *order, byTotal);
    for (uint32_t i = 0; i < functionCount && i < 160; i++) fprintf(out, "%5.1f%% %.300s\n", order[i]->total * 100.0 / all, order[i]->name);
    fprintf(out, "\nas a tree (share, by itself)\n");
    show(out, &root, 0, all, least);
    fclose(out);
}

#include "leave.h"
__attribute__((constructor)) static void begin(int count, char **arguments, char **environment) {
    leaveNoGap(environment, (const char *const[]){"DYLD_INSERT_LIBRARIES", NULL});  // not into programs it starts
    mainThread = pthread_self();
    samples = mmap(NULL, sizeof(Sample) * MOST, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    if (samples == MAP_FAILED) return;
    struct sigaction action = {0};
    action.sa_sigaction = tick;
    action.sa_flags = SA_SIGINFO | SA_RESTART;
    sigaction(SIGPROF, &action, NULL);
    struct itimerval every = {{0, 1000}, {0, 1000}};
    setitimer(ITIMER_PROF, &every, NULL);
    atexit(finish);
}

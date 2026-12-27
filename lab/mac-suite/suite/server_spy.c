// A listener inside an unmodified darlingserver (LD_PRELOAD), for channel_ends.py; suite/spy.sh puts it there. In any other process it does nothing.
//   SPY_HALT=FILE  once FILE exists, the first time that the server is about to receive from an event channel (a SOCK_SEQPACKET socket) that has a message waiting, end every
//               Mac program with SIGKILL and wait until they are gone; then go on. So the peer closes between epoll_wait() and recvmmsg(), as it can on
//               its own when a program ends at the wrong moment.
//   always      count what is allocated and given back, and note the callers of every 512th allocation. Over SPY_MB (200) not given back, write to
//               SPY_LOG: the answers of recvmmsg(), and the callers with the most memory. Then it stops the server (SIGSTOP), before it takes any more.
#define _GNU_SOURCE
#include <dirent.h>
#include <dlfcn.h>
#include <execinfo.h>
#include <malloc.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
enum { FRAMES = 7, SITES = 256 };
static int on; static const char *halt_wanted; static long limit_mb = 200;
static long begin; static long since(void);
static atomic_long made, freed, made_n, freed_n, calls, answers_full, answers_empty;
static atomic_int told;
static __thread int inside;
static struct { void *at[FRAMES]; size_t size; long count; } sites[SITES];
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static void *(*real_malloc)(size_t); static void (*real_free)(void *); static void *(*real_realloc)(void *, size_t); static void *(*real_calloc)(size_t, size_t);
static int (*real_recvmmsg)(int, struct mmsghdr *, unsigned, int, struct timespec *);
static char early[1 << 16]; static size_t early_used;
static void find(void) {
	if (real_malloc) return;
	inside++; real_calloc = dlsym(RTLD_NEXT, "calloc"); real_realloc = dlsym(RTLD_NEXT, "realloc"); real_free = dlsym(RTLD_NEXT, "free"); real_malloc = dlsym(RTLD_NEXT, "malloc"); inside--;
}
static void tell(void) {
	const char *name = getenv("SPY_LOG"); FILE *f = fopen(name ? name : "/run-folder/spy.log", "w"); if (!f) return;
	fprintf(f, "not given back: %ld MB of %ld MB asked for, in %ld ms; %ld allocations, %ld given back\n", (made - freed) >> 20, made >> 20, since() - begin, (long)made_n, (long)freed_n);
	fprintf(f, "recvmmsg on event channels: %ld answers, %ld of them a full batch, %ld with nothing but empty messages\n", (long)calls, (long)answers_full, (long)answers_empty);
	for (int round = 0; round < 6; round++) {
		int best = -1; for (int i = 0; i < SITES; i++) if (sites[i].count && (best < 0 || sites[i].count * sites[i].size > sites[best].count * sites[best].size)) best = i;
		if (best < 0) break;
		fprintf(f, "about %ld allocations of %zu bytes (%ld MB) by:\n", sites[best].count * 512, sites[best].size, (sites[best].count * 512 * (long)sites[best].size) >> 20); fflush(f);
		char **names = backtrace_symbols(sites[best].at, FRAMES); for (int i = 0; names && i < FRAMES && sites[best].at[i]; i++) fprintf(f, "    %s\n", strrchr(names[i], '/') ? strrchr(names[i], '/') + 1 : names[i]);
		sites[best].count = 0;
	}
	fclose(f);
}
static long since(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000 + t.tv_nsec / 1000000; }
static void note(void *p, size_t size) {
	if (!on || !p || inside) return;
	made += malloc_usable_size(p); long n = ++made_n;
	if (n % 512) { return; }
	inside++; void *at[FRAMES + 2] = {0}; int got = backtrace(at, FRAMES + 2); (void)got;
	pthread_mutex_lock(&lock);
	int i = 0; for (; i < SITES && sites[i].count; i++) if (sites[i].size == size && !memcmp(sites[i].at, at + 2, sizeof(sites[i].at))) break;
	if (i < SITES) { memcpy(sites[i].at, at + 2, sizeof(sites[i].at)); sites[i].size = size; sites[i].count++; }
	if (((made - freed) >> 20) > limit_mb && !told) { told = 1; tell(); raise(SIGSTOP); }
	pthread_mutex_unlock(&lock); inside--;
}
void *malloc(size_t n) { find(); if (!real_malloc) { void *p = early + early_used; early_used += (n + 15) & ~15ul; return p; } void *p = real_malloc(n); note(p, n); return p; }
void *calloc(size_t a, size_t b) { if (!real_calloc) { find(); if (!real_calloc) { void *p = early + early_used; early_used += (a * b + 15) & ~15ul; return p; } } void *p = real_calloc(a, b); note(p, a * b); return p; }
void *realloc(void *q, size_t n) { find(); if (on && q && !inside) { freed += malloc_usable_size(q); freed_n++; } void *p = real_realloc(q, n); note(p, n); return p; }
void free(void *p) { if (!p || ((char *)p >= early && (char *)p < early + sizeof(early))) return; find(); if (on && !inside) { freed += malloc_usable_size(p); freed_n++; } real_free(p); }
static int below(pid_t pid, pid_t *out, int n, int max) {
	char path[64]; snprintf(path, sizeof(path), "/proc/%d/task", pid); DIR *d = opendir(path); if (!d) return n;
	for (struct dirent *e; (e = readdir(d));) {
		if (e->d_name[0] == '.') continue;
		char file[400]; snprintf(file, sizeof(file), "/proc/%d/task/%s/children", pid, e->d_name); FILE *f = fopen(file, "r"); int c;
		while (f && fscanf(f, "%d", &c) == 1 && n < max) { out[n++] = c; n = below(c, out, n, max); }
		if (f) fclose(f);
	}
	closedir(d); return n;
}
int recvmmsg(int fd, struct mmsghdr *m, unsigned n, int flags, struct timespec *t) {
	if (!real_recvmmsg) real_recvmmsg = dlsym(RTLD_NEXT, "recvmmsg");
	int type = 0; socklen_t size = sizeof(type); if (on) getsockopt(fd, SOL_SOCKET, SO_TYPE, &type, &size);
	if (type == SOCK_SEQPACKET && halt_wanted && !access(halt_wanted, F_OK)) {
		char c; if (recv(fd, &c, 1, MSG_PEEK | MSG_DONTWAIT) > 0) {
			halt_wanted = 0; inside++; pid_t pids[512]; int many = below(getpid(), pids, 0, 512); for (int i = 0; i < many; i++) kill(pids[i], SIGKILL);
			usleep(400000); pthread_mutex_lock(&lock); memset(sites, 0, sizeof(sites)); made = freed = made_n = freed_n = 0; begin = since(); pthread_mutex_unlock(&lock);  // from here on
			char name[300]; snprintf(name, sizeof(name), "%s.halted", getenv("SPY_LOG")); FILE *f = fopen(name, "w"); if (f) { fprintf(f, "%d", many); fclose(f); }
			inside--;
		}
	}
	int got = real_recvmmsg(fd, m, n, flags, t);
	if (type == SOCK_SEQPACKET) { calls++; int full = 0; for (int i = 0; i < got; i++) full += m[i].msg_len > 0; if (got == (int)n) answers_full++; if (got > 0 && !full) answers_empty++; }
	return got;
}
__attribute__((constructor)) static void start(void) {
	char name[32] = ""; FILE *f = fopen("/proc/self/comm", "r"); if (f) { if (!fgets(name, sizeof(name), f)) name[0] = 0; fclose(f); }
	unsetenv("LD_PRELOAD");  // for the server only, not for what it starts
	find(); void *warm[4]; backtrace(warm, 4);
	if (getenv("SPY_MB")) limit_mb = atol(getenv("SPY_MB"));
	on = !strncmp(name, "darlingserver", 13); halt_wanted = on ? getenv("SPY_HALT") : NULL;
}

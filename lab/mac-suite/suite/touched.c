// touched.c: rides in a program (DYLD_INSERT_LIBRARIES) and writes down every Objective-C method that it uses, once: "-Class selector" or "+Class selector", the class being the one that has the method.
// It costs next to nothing: the runtime looks a method up slowly the first time and keeps it in the class's cache, and only the slow way comes past here. (The runtime's own log, instrumentObjcMessageSends,
// keeps nothing in the cache and is a hundred times slower; its place is taken, nothing in the runtime is changed.) A method that asks whether another is there counts that one as used.
// As atlas.dylib (cloud/probe.sh atlas, farm.py with ATLAS=1) it also says which function of the app used them: the explorer names each function before it tries it (seam_part), "P name" is written, and all caches
// are emptied, so that what is used again is looked up and written down again. It isn't to ride together with seam or swap, which have a seam_part of their own.
//   TOUCHED=FOLDER    where to write, one file for each process: PROGRAM.PID; the end of the file is filled with zeros. Without it nothing happens.
#include <fcntl.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#ifndef ATLAS
#define ATLAS 0
#endif
typedef struct objc_selector *SEL;
extern void instrumentObjcMessageSends(signed char on);
extern _Bool logMessageSend(_Bool isClass, const char *of, const char *by, SEL selector);
extern void sys_icache_invalidate(void *start, size_t length);
#define MOST ((size_t)(ATLAS ? 96 : 16) << 20)
static char *text;
static _Atomic size_t used;

static _Bool touched(_Bool isClass, const char *of, const char *by, SEL selector) {
	size_t a = strlen(by), b = strlen((const char *)selector), n = a + b + 3;
	size_t at = atomic_fetch_add(&used, n);
	if (at + n <= MOST) {
		char *p = text + at;
		memcpy(p + 1, by, a); p[a + 1] = ' '; memcpy(p + a + 2, selector, b); p[n - 1] = '\n'; p[0] = isClass ? '+' : '-';
	}
	return 1;  // into the cache with it
}

#if ATLAS
__attribute__((visibility("default"))) void seam_part(const char *name) {
	if (!text || !name) return;
	size_t n = strnlen(name, 590) + 3;
	instrumentObjcMessageSends(0);
	size_t at = atomic_fetch_add(&used, n);
	if (at + n <= MOST) {
		char *p = text + at; memcpy(p, "P ", 2); memcpy(p + 2, name, n - 3); p[n - 1] = '\n';
		for (size_t i = 2; i < n - 1; i++) if (p[i] == '\n') p[i] = ' ';
	}
	instrumentObjcMessageSends(1);  // this empties all caches
}
#endif

__attribute__((constructor)) static void begin(void) {
	const char *folder = getenv("TOUCHED"), *name = getprogname();
	if (!folder || !*folder) return;
	char path[1100]; snprintf(path, sizeof path, "%s/%s.%d", folder, name ?: "program", getpid());
	int f = open(path, O_RDWR | O_CREAT | O_TRUNC, 0644);
	if (f < 0 || ftruncate(f, MOST)) return;
	text = mmap(NULL, MOST, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0); close(f);
	if (text == MAP_FAILED) return;
	uint8_t *door = (uint8_t *)logMessageSend; uint64_t to = (uint64_t)touched;
	uintptr_t page = (uintptr_t)door & ~(uintptr_t)0x3fff;
	if (mprotect((void *)page, 0x8000, PROT_READ | PROT_WRITE)) return;
#if __arm64__
	uint32_t jump[] = { 0x58000050, 0xd61f0200 };  // ldr x16, the address behind this; br x16
	memcpy(door, jump, 8); memcpy(door + 8, &to, 8);
#else
	memcpy(door, "\x49\xbb", 2); memcpy(door + 2, &to, 8); memcpy(door + 10, "\x41\xff\xe3", 3);  // movabs r11, address; jmp r11
#endif
	mprotect((void *)page, 0x8000, PROT_READ | PROT_EXEC);
	sys_icache_invalidate(door, 16);
	instrumentObjcMessageSends(1);
}

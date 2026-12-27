// thread_ends_on_a_fibre.c: a thread that has gone over to a stack of its own making (a coroutine) ends there with pthread_exit(). The page below that stack isn't there.
//   clang -o t thread_ends_on_a_fibre.c && ./t        needs a whole Darling; on macOS it must pass too
#include "check.h"
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
static void away(void) { pthread_exit((void *)7); }
static void *runs(void *a) {
  char *m = mmap(NULL, 4 << 20, PROT_NONE, MAP_ANON | MAP_PRIVATE, -1, 0), *low = (char *)(((uintptr_t)m + 0x1fffff) & ~(uintptr_t)0xffff) + 0x8000; mprotect(low, 0x8000, PROT_READ | PROT_WRITE); // 32 KB, with nothing at the 64 KB boundary below
  void *top = low + 0x8000 - 256;
#if defined(__x86_64__)
  __asm__ volatile("mov %0, %%rsp\n\tpush $0\n\tjmp *%1" :: "r"(top), "r"(away));
#else
  __asm__ volatile("mov sp, %0\n\tbr %1" :: "r"(top), "r"(away));
#endif
  return NULL;
}
int main(void) { for (int i = 0; i < 20; i++) { pthread_t t; void *r = NULL; pthread_create(&t, NULL, runs, NULL); pthread_join(t, &r); if (r != (void *)7) { expect(0, "it ends with its value", "%p", r); return finish(); } } expect(1, "20 threads ended on a fibre", ""); return finish(); }

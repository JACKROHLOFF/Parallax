// thread_get_state() of a thread that runs answers where it runs: XNU stops it for the question (osfmk/kern/thread_act.c,
// thread_get_state_internal: thread_hold, thread_stop, machine_thread_get_state). The Objective-C runtime asks every thread
// this way whether it reads a method cache, before it frees old caches.
#include "watch.h"
#include <mach/mach.h>
static volatile int over, in;
__attribute__((noinline, aligned(4096))) static void spin(void) { in = 1; while (!over) __asm__ volatile("nop\n nop\n nop\n nop"); }
__attribute__((noinline, aligned(4096))) static void after_spin(void) { __asm__ volatile("nop"); }
static void *spinner(void *_) { spin(); after_spin(); return NULL; }
static uint64_t pc_of(thread_t t, kern_return_t *r) {
#if __arm64__
    arm_thread_state64_t s; mach_msg_type_number_t n = ARM_THREAD_STATE64_COUNT; *r = thread_get_state(t, ARM_THREAD_STATE64, (thread_state_t)&s, &n); return arm_thread_state64_get_pc(s);
#else
    x86_thread_state64_t s; mach_msg_type_number_t n = x86_THREAD_STATE64_COUNT; *r = thread_get_state(t, x86_THREAD_STATE64, (thread_state_t)&s, &n); return s.__rip;
#endif
}
int main(void) {
    watch(); int s = sit("asking"), asked = 0, wrong = 0; pthread_t t; pthread_create(&t, NULL, spinner, NULL); while (!in); thread_t p = pthread_mach_thread_np(t);
    uint64_t lo = (uint64_t)(uintptr_t)spin, hi = lo + 4096, first = 0; kern_return_t r = 0, kr;
    for (int i = 0; i < 200; i++) { uint64_t pc = pc_of(p, &kr); asked++; if (kr || pc < lo || pc >= hi) { if (!wrong++) first = pc, r = kr; } atomic_fetch_add(&seat[s].pulse, 1); usleep(200); }
    CHECK("where-a-running-thread-is", !wrong, "%d of %d answers outside of its loop 0x%llx-0x%llx, the first: 0x%llx (result 0x%x)", wrong, asked, lo, hi, first, r);
    at(s, "suspended"); int w2 = 0;
    for (int i = 0; i < 200; i++) { thread_suspend(p); uint64_t pc = pc_of(p, &kr); thread_resume(p); if (kr || pc < lo || pc >= hi) w2++; atomic_fetch_add(&seat[s].pulse, 1); }
    CHECK("where-a-suspended-thread-is", !w2, "%d of 200 wrong", w2);
    over = 1; at(s, "join"); pthread_join(t, NULL); END(); return wrong || w2;
}

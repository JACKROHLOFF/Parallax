// A joined, detached or cancelled thread leaves no memory behind: the regions of the task are counted (vm_region) before and after
// 2000 threads of each kind.
#include "watch.h"
#include <mach/mach.h>
#include <mach/mach_vm.h>
static unsigned long regions(double *mb) { mach_vm_address_t a = 0; mach_vm_size_t z; unsigned long n = 0; *mb = 0; for (;;) { vm_region_basic_info_data_64_t i; mach_msg_type_number_t c = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t o; if (mach_vm_region(mach_task_self(), &a, &z, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&i, &c, &o)) return n; n++; if (i.protection & VM_PROT_WRITE) *mb += (double)z / 1e6; a += z; } }
static atomic_int in, ran; static void *back(void *v) { atomic_fetch_add(&ran, 1); return v; } static void *leaves(void *v) { pthread_exit(v); } static void *slow(void *v) { usleep(300); return v; } static void *asleep(void *v) { in = 1; for (;;) sleep(1000), pthread_testcancel(); return v; }
int main(void) {
    watch(); int s = sit("threads"); static const char *const name[] = {"joined-after-the-end", "joined-while-it-runs", "pthread_exit", "detached", "cancelled"}; pthread_t t; for (int i = 0; i < 50; i++) { pthread_create(&t, NULL, back, NULL); pthread_join(t, NULL); }
    for (int k = 0; k < 5; k++) {
        double m0, m1; unsigned long a = regions(&m0); int fail = 0; ran = 0;
        for (int i = 0; i < 2000; i++) { at(s, name[k]); in = 0; int e = pthread_create(&t, NULL, k == 1 ? slow : k == 2 ? leaves : k == 4 ? asleep : back, NULL); if (e) { fail++; continue; } if (k == 0) usleep(150); if (k == 3) { pthread_detach(t); while (ran < i + 1 - fail) sched_yield(); continue; } if (k == 4) { while (!in) sched_yield(); pthread_cancel(t); } e = pthread_join(t, NULL); if (e) fail++; }
        usleep(200000); unsigned long b = regions(&m1); note(name[k], "%lu regions before, %lu after, %.1f MB more, %d failed", a, b, m1 - m0, fail); if (b > a + 200) WRONG(name[k], "2000 threads left %lu regions behind", b - a);
    }
    return finish("threads-leave-nothing");
}

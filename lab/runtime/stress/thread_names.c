// A thread that has ended leaves no Mach port name behind: the kernel gives back the name that the thread had for itself
// (XNU's pthread kext, _bsdthread_terminate(): mach_port_deallocate(kthport)). Counted over 300 threads, joined, detached and left by pthread_exit().
#include "watch.h"
#include <mach/mach.h>
static unsigned names(unsigned *dead) { mach_port_name_array_t n; mach_port_type_array_t t; mach_msg_type_number_t a, b; if (mach_port_names(mach_task_self(), &n, &a, &t, &b)) return 0; *dead = 0; for (unsigned i = 0; i < b; i++) *dead += (t[i] & MACH_PORT_TYPE_DEAD_NAME) != 0; vm_deallocate(mach_task_self(), (vm_address_t)n, a * sizeof *n); vm_deallocate(mach_task_self(), (vm_address_t)t, b * sizeof *t); return a; }
static atomic_int ended; static int way;
static void *f(void *_) { ended++; if (way == 2) pthread_exit(NULL); return NULL; }
int main(void) {
    watch(); static const char *const n[] = {"joined", "detached", "pthread_exit"}; int s = sit("threads");
    for (way = 0; way < 3; way++) {
        unsigned d0, d1; pthread_t w; pthread_create(&w, NULL, f, NULL); pthread_join(w, NULL); unsigned a = names(&d0); ended = 0;
        for (int i = 0; i < 300; i++) { pthread_t t; int e = pthread_create(&t, NULL, f, NULL); if (e) { WRONG("pthread_create", "%d", e); continue; } if (way == 1) { pthread_detach(t); while (ended <= i) usleep(50); } else pthread_join(t, NULL); atomic_fetch_add(&seat[s].pulse, 1); }
        usleep(300000); unsigned b = names(&d1); note(n[way], "%u names before, %u after, dead names %u and %u", a, b, d0, d1); if (b > a + 30) WRONG(n[way], "300 threads left %u names behind", b - a);
    }
    return finish("names-of-ended-threads");
}

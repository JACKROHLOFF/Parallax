// task_threads() answers with memory made in the caller. XNU never fails it because of a signal. The Objective-C runtime ends
// the program when it fails (objc-cache.mm: "task_threads failed (result 0x1000440c)").
#include "watch.h"
#include <mach/mach.h>
#include <signal.h>
#include <sched.h>
static atomic_int over, hits; static pthread_t target;
static void hit(int s) { atomic_fetch_add(&hits, 1); }
static void *hitter(void *us) { while (!over) { pthread_kill(target, SIGUSR1); usleep((useconds_t)(uintptr_t)us); } return NULL; }
int main(void) {
    watch(); int s = sit("start"), calls = 0, failed = 0; target = pthread_self();
    struct sigaction a = {.sa_handler = hit, .sa_flags = SA_RESTART}; sigaction(SIGUSR1, &a, NULL);
    int pauses[] = {2000, 300, 40}; double each = budget(15) / 3;
    for (int k = 0; k < 3; k++) {
        pthread_t h; over = 0; pthread_create(&h, NULL, hitter, (void *)(uintptr_t)pauses[k]);
        int c = 0, f = 0, h0 = hits; double t0 = seconds(), worst = 0;
        at(s, k == 0 ? "a signal every 2 ms" : k == 1 ? "a signal every 0.3 ms" : "a signal every 0.04 ms");
        for (double until = t0 + each; seconds() < until;) {
            thread_act_array_t list; mach_msg_type_number_t n; double b = seconds();
            kern_return_t r = task_threads(mach_task_self(), &list, &n); double d = seconds() - b; if (d > worst) worst = d;
            c++;
            if (r) { f++; WRONG("task_threads", "0x%x under a signal every %d us", r, pauses[k]); }
            else { for (unsigned i = 0; i < n; i++) mach_port_deallocate(mach_task_self(), list[i]); vm_deallocate(mach_task_self(), (vm_address_t)list, n * sizeof *list); }
            atomic_fetch_add(&seat[s].pulse, 1);
        }
        over = 1; at(s, "join"); pthread_join(h, NULL);
        note("task_threads-calls", "%d with %d signals at a pause of %d us: %d failed, worst call %.1f ms", c, hits - h0, pauses[k], f, worst * 1e3); calls += c; failed += f;
    }
    return finish("task_threads-never-fails");
}

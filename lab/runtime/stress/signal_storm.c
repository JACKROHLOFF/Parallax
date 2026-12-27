// Signals while threads read, send Mach messages, wait for mutexes and sleep. Each signal is sent only after the one before was
// counted, so every one must be counted once. SA_RESTART calls never say EINTR for read(); data and messages stay exact;
// a handler with SA_ONSTACK stands on its stack; suspending and resuming a thread (thread_suspend) is no signal and ends no sleep.
#include "watch.h"
#include <mach/mach.h>
#include <poll.h>
#include <signal.h>
#include <sys/select.h>
#ifdef __arm64__
#define SP(m) __darwin_arm_thread_state64_get_sp((m)->__ss)
#else
#define SP(m) (m)->__ss.__rsp
#endif
static double until; static atomic_int over;
struct man { pthread_t t; atomic_ulong got, sent, wrong_stack, work, eintr; atomic_int ready, gone; int way; char *alt; int pipe[2]; mach_port_t port; };
static struct man men[6]; static __thread struct man *me; // a handler without SA_ONSTACK stays where the interrupted code stood, which may be another handler on the signal stack
static void on_usr1(int s) { struct man *m = me; if (!m) { WRONG("handler", "on a thread without a seat"); return; } int x; char *here = (char *)&x; if (!(here >= m->alt && here < m->alt + 65536)) m->wrong_stack++; int e = errno; errno = 1234; m->got++; errno = e; }
static void on_usr2(int s, siginfo_t *i, void *c) { struct man *m = me; if (!m) return; int x; char *here = (char *)&x, *from = (char *)SP(((ucontext_t *)c)->uc_mcontext); if (here >= m->alt && here < m->alt + 65536 && !(from >= m->alt && from < m->alt + 65536)) m->wrong_stack++; if (s != SIGUSR2 || !i || i->si_signo != SIGUSR2) WRONG("siginfo", "%d", i ? i->si_signo : -1); m->got++; }
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t co = PTHREAD_COND_INITIALIZER; static unsigned long both, turn;
static void *man(void *p) {
    struct man *m = me = p; m->alt = malloc(65536); stack_t st = {.ss_sp = m->alt, .ss_size = 65536}; sigaltstack(&st, NULL); static const char *const n[] = {"read", "mach_msg", "mutex and cond", "mutex and cond", "task_threads", "memory"}; int s = sit(n[m->way]); m->ready = 1; unsigned next = 0;
    while (!over || m->way < 2) { // these two read until the feeder has said the last word: it must not stand at a full pipe or queue
        if (m->way == 0) { unsigned v; size_t k = 0; while (k < 4) { ssize_t g = read(m->pipe[0], (char *)&v + k, 4 - k); if (g < 0) { if (errno == EINTR) m->eintr++; else WRONG("read", "%s", strerror(errno)); } else if (!g) goto out; else k += (size_t)g; } if (v != next++) WRONG("read-order", "%u for %u", v, next - 1); }
        else if (m->way == 1) { struct { mach_msg_header_t h; unsigned v; mach_msg_trailer_t t; } b; kern_return_t r = mach_msg(&b.h, MACH_RCV_MSG, 0, sizeof b, m->port, MACH_MSG_TIMEOUT_NONE, MACH_PORT_NULL); if (r) WRONG("mach_msg-receive", "0x%x", r); else { if (b.v == ~0u) goto out; if (b.v != next++) WRONG("message-order", "%u for %u", b.v, next - 1); } }
        else if (m->way <= 3) { pthread_mutex_lock(&mu); while (turn % 2 != (unsigned)m->way - 2 && !over) { int e = pthread_cond_wait(&co, &mu); if (e) WRONG("cond_wait", "%d", e); } turn++; both++; pthread_cond_broadcast(&co); pthread_mutex_unlock(&mu); }
        else if (m->way == 4) { thread_act_array_t l; mach_msg_type_number_t c; kern_return_t r = task_threads(mach_task_self(), &l, &c); if (r) WRONG("task_threads", "0x%x", r); else { for (unsigned i = 0; i < c; i++) mach_port_deallocate(mach_task_self(), l[i]); vm_deallocate(mach_task_self(), (vm_address_t)l, c * sizeof *l); } }
        else { vm_address_t a = 0; kern_return_t r = vm_allocate(mach_task_self(), &a, 32768, VM_FLAGS_ANYWHERE); if (r) WRONG("vm_allocate", "0x%x", r); else { memset((void *)a, 3, 32768); vm_offset_t d; mach_msg_type_number_t c; r = vm_read(mach_task_self(), a, 32768, &d, &c); if (r) WRONG("vm_read", "0x%x", r); else { if (c != 32768 || ((char *)d)[32767] != 3) WRONG("vm_read-data", "%u", c); vm_deallocate(mach_task_self(), d, c); } vm_deallocate(mach_task_self(), a, 32768); } mach_port_t h = mach_host_self(), t = mach_thread_self(); if (!h || t != pthread_mach_thread_np(pthread_self())) WRONG("mach_thread_self", "host 0x%x, thread 0x%x for 0x%x", h, t, pthread_mach_thread_np(pthread_self())); mach_port_deallocate(mach_task_self(), h); mach_port_deallocate(mach_task_self(), t); }
        m->work++; atomic_fetch_add(&seat[s].pulse, 1);
    }
out:; rise(s); m->gone = 1; while (!atomic_load(&over) || over < 2) usleep(1000); return NULL;
}
static void *feeder(void *_) { int s = sit("feeder"); unsigned v = 0; while (!over) { write(men[0].pipe[1], &v, 4); struct { mach_msg_header_t h; unsigned v; } b = {{MACH_MSGH_BITS(MACH_MSG_TYPE_MAKE_SEND, 0), sizeof b, men[1].port}, v}; kern_return_t r = mach_msg(&b.h, MACH_SEND_MSG, sizeof b, 0, 0, MACH_MSG_TIMEOUT_NONE, 0); if (r) WRONG("mach_msg-send", "0x%x", r); v++; if (v % 64 == 0) usleep(300); atomic_fetch_add(&seat[s].pulse, 1); } close(men[0].pipe[1]); struct { mach_msg_header_t h; unsigned v; } b = {{MACH_MSGH_BITS(MACH_MSG_TYPE_MAKE_SEND, 0), sizeof b, men[1].port}, ~0u}; mach_msg(&b.h, MACH_SEND_MSG, sizeof b, 0, 0, MACH_MSG_TIMEOUT_NONE, 0); rise(s); return NULL; }
// sleeps that nothing may end early: no signal goes to this thread, it is only suspended and resumed
static atomic_int asleep; static atomic_ulong naps, early[3]; static atomic_int slept;
static void *sleeper(void *_) { int s = sit("sleeper"), w = 0; asleep = 1; while (!slept) { int e = 0, r; double b = seconds(); if (w == 0) { struct timespec t = {0, 30000000}; r = nanosleep(&t, NULL); } else if (w == 1) r = poll(NULL, 0, 30); else { struct timeval t = {0, 30000}; r = select(0, NULL, NULL, NULL, &t); } e = errno; double d = seconds() - b; if (r != 0 || d < 0.029) { early[w]++; if (early[w] == 1) WRONG(w == 0 ? "nanosleep-of-a-suspended-thread" : w == 1 ? "poll-of-a-suspended-thread" : "select-of-a-suspended-thread", "%d %s after %.1f of 30 ms", r, r ? strerror(e) : "", d * 1e3); } naps++; w = (w + 1) % 3; atomic_fetch_add(&seat[s].pulse, 1); } rise(s); return NULL; }
int main(void) {
    watch(); int s = sit("setup"); struct sigaction a = {.sa_handler = on_usr1, .sa_flags = SA_RESTART | SA_ONSTACK}; sigaction(SIGUSR1, &a, NULL); struct sigaction b = {.sa_sigaction = on_usr2, .sa_flags = SA_SIGINFO}; sigaction(SIGUSR2, &b, NULL);
    pipe(men[0].pipe); mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &men[1].port); for (int i = 0; i < 6; i++) { men[i].way = i; pthread_create(&men[i].t, NULL, man, &men[i]); while (!men[i].ready) usleep(100); } pthread_t f; pthread_create(&f, NULL, feeder, NULL);
    unsigned r = 4242; unsigned long total = 0, waits = 0; double worst = 0; double each = budget(20);
    for (int phase = 0; phase < 2; phase++) { // first with SA_RESTART only, then the other handler mixed in
        until = seconds() + each * 0.4; unsigned long eintr0 = men[0].eintr;
        while (seconds() < until) {
            struct man *m = &men[rnd(&r) % 6]; int sig = phase && rnd(&r) & 1 ? SIGUSR2 : SIGUSR1; unsigned long want = m->got + 1; at(s, "signal until counted"); int e = pthread_kill(m->t, sig); if (e) { WRONG("pthread_kill", "%d", e); continue; } m->sent++; total++;
            double t = seconds(); while (m->got < want) { if (seconds() - t > 10) { WRONG("signal-lost", "%s to the thread of way %d", sig == SIGUSR1 ? "SIGUSR1" : "SIGUSR2", m->way); m->got++; break; } sched_yield(); } double d = seconds() - t; if (d > worst) worst = d; if (rnd(&r) % 8 == 0) usleep(rnd(&r) % 200);
        }
        if (!phase) CHECK("no-EINTR-with-SA_RESTART", men[0].eintr == eintr0, "%lu reads ended with EINTR", men[0].eintr - eintr0);
    }
    usleep(50000); for (int i = 0; i < 6; i++) { if (men[i].got != men[i].sent) WRONG("signal-count", "thread %d: %lu sent, %lu counted", i, men[i].sent, men[i].got); if (men[i].wrong_stack) WRONG("handler-stack", "thread %d: %lu times on the wrong stack", i, men[i].wrong_stack); }
    note("signals", "%lu, slowest %.1f ms", total, worst * 1e3); note("work", "read %lu, mach_msg %lu, cond %lu+%lu, task_threads %lu, memory %lu", men[0].work, men[1].work, men[2].work, men[3].work, men[4].work, men[5].work);
    at(s, "stop"); over = 1; pthread_mutex_lock(&mu); pthread_cond_broadcast(&co); pthread_mutex_unlock(&mu); pthread_join(f, NULL); for (int i = 0; i < 6; i++) while (!men[i].gone) { usleep(1000); pthread_cond_broadcast(&co); } over = 2; for (int i = 0; i < 6; i++) pthread_join(men[i].t, NULL);
    if (both != men[2].work + men[3].work) WRONG("counter-under-a-mutex", "%lu for %lu", both, men[2].work + men[3].work);
    pthread_t z; pthread_create(&z, NULL, sleeper, NULL); while (!asleep) usleep(100); thread_t zp = pthread_mach_thread_np(z); unsigned long halts = 0; until = seconds() + each * 0.2; at(s, "suspend and resume a sleeper");
    while (seconds() < until) { usleep(rnd(&r) % 9000); kern_return_t k = thread_suspend(zp); if (k) WRONG("thread_suspend", "0x%x", k); k = thread_resume(zp); if (k) WRONG("thread_resume", "0x%x", k); halts++; atomic_fetch_add(&seat[s].pulse, 1); }
    slept = 1; at(s, "join the sleeper"); pthread_join(z, NULL); note("suspensions", "%lu during %lu naps; ended early: nanosleep %lu, poll %lu, select %lu", halts, naps, early[0], early[1], early[2]);
    return finish("signals-exact");
}

// build: -DPRIVATE=1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sys/event.h>
#include <pthread/workqueue_private.h>
#include <pthread/qos_private.h>
static int fds[2]; static atomic_int calls, zero, inside, twice, enabled = 1; static atomic_int left = 3000;
static void any(pthread_priority_t p) { puts("workqueue function"); }
static void enable(uint16_t f) { struct kevent_qos_s e[1] = {{ .ident = fds[1], .filter = EVFILT_WRITE, .flags = f | EV_UDATA_SPECIFIC | EV_DISPATCH, .fflags = NOTE_LOWAT, .data = 1, .qos = (int32_t)_pthread_qos_class_encode(QOS_CLASS_USER_INITIATED, 0, 0) }}; int r = kevent_qos(-1, e, 1, e, 1, NULL, NULL, KEVENT_FLAG_WORKQ | KEVENT_FLAG_ERROR_EVENTS); if (r) printf("kevent_qos %d\n", r); }
static void events(void **buf, int *count) { calls++; if (!*count) { zero++; return; } if (enabled-- != 1) twice++; if (--left <= 0) return; enabled++; enable(EV_ENABLE); }
int main(void) { pipe(fds); _pthread_workqueue_init_with_kevent(any, events, 0, 0); enable(EV_ADD); for (int i = 0; i < 80 && left > 0; i++) usleep(100000); usleep(300000); printf("calls %d, without events %d, without being enabled %d, left %d\n", calls, zero, twice, left); }

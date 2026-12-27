// channels MODE CHILDREN SECONDS: programs that wait for Mach messages with kqueue, as every Mac app does through libdispatch, and end in the
// middle of it. Each has two threads that send messages to their own ports and take them out with kevent, for a few milliseconds. Then it ends:
//   finish  stops its threads, takes its events out of the queue, closes the queue, and returns from main
//   exit    calls exit() while the threads go on
//   term    gets SIGTERM from its parent      kill    gets SIGKILL from its parent
// Prints how many ended, and how many of them could not start.
#include <mach/mach.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/event.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>
extern char **environ;
static volatile int stop;
typedef struct { mach_msg_header_t head; char body[64]; } Out;
typedef struct { mach_msg_header_t head; char body[64]; mach_msg_max_trailer_t trailer; char more[256]; } In;
static double now(void) { struct timeval t; gettimeofday(&t, NULL); return t.tv_sec + t.tv_usec / 1e6; }
static void *work(void *unused) {
	enum { PORTS = 4 };
	int queue = kqueue(); mach_port_t ports[PORTS]; In in[PORTS];
	for (int i = 0; i < PORTS; i++) {
		mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &ports[i]);
		mach_port_insert_right(mach_task_self(), ports[i], ports[i], MACH_MSG_TYPE_MAKE_SEND);
		struct kevent64_s add; EV_SET64(&add, ports[i], EVFILT_MACHPORT, EV_ADD | EV_ENABLE, MACH_RCV_MSG, 0, 0, (uint64_t)&in[i], sizeof(in[i]));
		if (kevent64(queue, &add, 1, NULL, 0, 0, NULL) < 0) _exit(3);
	}
	for (unsigned n = 0; !stop; n++) {
		Out out; memset(&out, 0, sizeof(out)); out.head.msgh_bits = MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0); out.head.msgh_size = sizeof(out); out.head.msgh_remote_port = ports[n % PORTS];
		mach_msg(&out.head, MACH_SEND_MSG | MACH_SEND_TIMEOUT, sizeof(out), 0, MACH_PORT_NULL, 50, MACH_PORT_NULL);
		struct kevent64_s got; struct timespec wait = {0, 20000000}; kevent64(queue, NULL, 0, &got, 1, 0, &wait);
	}
	for (int i = 0; i < PORTS; i++) { struct kevent64_s del; EV_SET64(&del, ports[i], EVFILT_MACHPORT, EV_DELETE, 0, 0, 0, 0, 0); kevent64(queue, &del, 1, NULL, 0, 0, NULL); }
	close(queue); return NULL;
}
static int child(const char *mode, int ms) {
	pthread_t threads[2]; for (int i = 0; i < 2; i++) pthread_create(&threads[i], NULL, work, NULL);
	(void)!write(1, "+", 1); usleep(ms * 1000);
	if (!strcmp(mode, "finish")) { stop = 1; for (int i = 0; i < 2; i++) pthread_join(threads[i], NULL); return 0; }
	if (!strcmp(mode, "exit")) exit(0);
	pause(); return 0;
}
int main(int argc, char **argv) {
	if (argc == 4 && !strcmp(argv[1], "child")) return child(argv[2], atoi(argv[3]));
	if (argc < 4) return 2;
	const char *mode = argv[1]; int many = atoi(argv[2]), ended = 0, failed = 0; double end = now() + atof(argv[3]); srand(getpid());
	while (now() < end) {
		pid_t pids[64]; int ready[2]; pipe(ready); if (many > 64) many = 64;
		posix_spawn_file_actions_t to; posix_spawn_file_actions_init(&to); posix_spawn_file_actions_adddup2(&to, ready[1], 1); posix_spawn_file_actions_addclose(&to, ready[0]);
		for (int i = 0; i < many; i++) {
			char ms[8]; snprintf(ms, sizeof(ms), "%d", 5 + rand() % 30); char *args[] = {argv[0], "child", (char *)mode, ms, NULL};
			if (posix_spawn(&pids[i], argv[0], &to, NULL, args, environ)) { pids[i] = 0; failed++; }
		}
		close(ready[1]); posix_spawn_file_actions_destroy(&to);
		char c; for (int i = 0; i < many; i++) if (read(ready[0], &c, 1) != 1) break;  // each has started its threads
		int sig = !strcmp(mode, "kill") ? SIGKILL : !strcmp(mode, "term") ? SIGTERM : 0;
		if (sig) { usleep(5000 + rand() % 20000); for (int i = 0; i < many; i++) if (pids[i]) kill(pids[i], sig); }
		for (int i = 0; i < many; i++) if (pids[i]) { int s; waitpid(pids[i], &s, 0); ended++; if (WIFEXITED(s) && WEXITSTATUS(s)) failed++; }
		close(ready[0]);
	}
	printf("%s: %d programs ended, %d failed\n", mode, ended, failed); return 0;
}

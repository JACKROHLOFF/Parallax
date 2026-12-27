#include "shim/mock.h"
#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
struct value { char *text; uint64_t number; size_t count; struct value **items; };
static xpc_object_t new_value(void) { return calloc(1, sizeof(struct value)); }
xpc_object_t xpc_array_create(void *a, size_t n) { return new_value(); }
void xpc_array_set_string(xpc_object_t a, size_t i, const char *s) { a->items = realloc(a->items, (a->count + 1) * sizeof *a->items); a->items[a->count++] = xpc_string_create(s); }
size_t xpc_array_get_count(xpc_object_t a) { return a->count; }
const char *xpc_array_get_string(xpc_object_t a, size_t i) { return i < a->count ? a->items[i]->text : 0; }
bool xpc_array_apply(xpc_object_t a, bool (^f)(size_t, xpc_object_t)) { for (size_t i = 0; i < a->count; i++) if (!f(i, a->items[i])) return false; return true; }
void xpc_release(xpc_object_t v) {}
xpc_object_t xpc_string_create(const char *s) { xpc_object_t v = new_value(); v->text = strdup(s); return v; }
const char *xpc_string_get_string_ptr(xpc_object_t v) { return v->text; }
xpc_object_t xpc_date_create(int64_t n) { xpc_object_t v = new_value(); v->number = n; return v; }
int64_t xpc_date_get_value(xpc_object_t v) { return v->number; }
xpc_object_t xpc_uint64_create(uint64_t n) { return xpc_date_create(n); }
uint64_t xpc_uint64_get_value(xpc_object_t v) { return v->number; }
void *_NSConcreteStackBlock[32], *_NSConcreteGlobalBlock[32];
void *_Block_copy(const void *b) { return (void *) b; } /* used while its maker still runs */
void _Block_release(const void *b) {}
void _Block_object_dispose(const void *o, const int f) {}
void _Block_object_assign(void *d, const void *o, const int f) { *(const void **) d = o; }
const char *const sys_signame[65] = { "0", "hup", "int", "quit", "ill", "trap", "abrt", "bus", "fpe", "kill", "usr1", "segv", "usr2", "pipe", "alrm", "term" };
extern char *program_invocation_short_name;
const char *getprogname(void) { return program_invocation_short_name; }
static size_t slurp(const char *path, char *to, size_t room) { int f = open(path, O_RDONLY); ssize_t n = f < 0 ? -1 : read(f, to, room); if (f >= 0) close(f); return n < 0 ? 0 : n; }
int sysctl(int *mib, unsigned n, void *old, size_t *size, void *new, size_t newsize)
{
	char path[64], text[4096];
	if (mib[1] == KERN_ARGMAX) { *(int *) old = 1 << 20; return 0; }
	if (mib[1] == KERN_PROCARGS2) {
		char *o = old; size_t got;
		snprintf(path, sizeof path, "/proc/%d/cmdline", mib[2]);
		memcpy(o + 4, "/bin/prog\0\0\0\0", 13);
		if (!(got = slurp(path, o + 17, *size - 17))) { errno = EINVAL; return -1; }
		int count = 0; for (size_t i = 0; i < got; i++) count += !o[17 + i];
		memcpy(o, &count, 4); memcpy(o + 17 + got, "HOME=/\0", 7); *size = 17 + got + 7;
		return 0;
	}
	size_t room = old ? *size / sizeof(struct kinfo_proc) : 0, have = 0; struct dirent *e; DIR *d = opendir("/proc");
	while ((e = readdir(d))) {
		int pid = atoi(e->d_name), ppid, pgid, tty; unsigned long long start; struct stat st;
		if (pid <= 0) continue;
		snprintf(path, sizeof path, "/proc/%d/stat", pid);
		size_t got = slurp(path, text, sizeof text - 1); text[got] = 0;
		char *open = strchr(text, '('), *close = strrchr(text, ')');
		if (!got || !close || sscanf(close + 2, "%*c %d %d %*d %d %*d %*u %*u %*u %*u %*u %*u %*u %*d %*d %*d %*d %*d %*d %llu", &ppid, &pgid, &tty, &start) != 4 || stat(path, &st)) continue;
		if (old && have == room) { closedir(d); errno = ENOMEM; return -1; }
		if (old) {
			struct kinfo_proc *k = (struct kinfo_proc *) old + have; memset(k, 0, sizeof *k); *close = 0;
			k->kp_proc.p_pid = pid; snprintf(k->kp_proc.p_comm, 17, "%s", open + 1); k->kp_proc.p_starttime.tv_sec = start / 100; k->kp_proc.p_starttime.tv_usec = start % 100 * 10000; k->kp_proc.p_flag = tty ? P_CONTROLT : 0;
			k->kp_eproc.e_ppid = ppid; k->kp_eproc.e_pgid = pgid; k->kp_eproc.e_tdev = tty; k->kp_eproc.e_ucred.cr_uid = k->kp_eproc.e_pcred.p_ruid = st.st_uid; k->kp_eproc.e_pcred.p_rgid = st.st_gid;
		}
		have++;
	}
	closedir(d); *size = have * sizeof(struct kinfo_proc);
	return 0;
}

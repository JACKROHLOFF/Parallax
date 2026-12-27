// dt.c: the other half of include/darwintest.h. A test program has many tests: "-l" names them, "-n NAME" runs one (what Apple's tests expect when they start themselves again).
// What is said is one line each on standard output, so that children of a test are heard too: "[PASS] ...", "[FAIL] ...", "[SKIP] ...", "[LOG] ..."; at the end "[END] NAME RESULT".
#include "include/darwintest.h"
#include <Block.h>
#include <crt_externs.h>
#define environ (*_NSGetEnviron())
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <pthread.h>
#include <spawn.h>
#include <stdatomic.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/sysctl.h>

static dt_test *tests; static struct dt_about all = { .enabled = 1 };
__thread int dt_flags; int dt_result; const char *dt_name = "";
static _Atomic int failed, passed; static pid_t first; static void (*ends[32])(void); static int end_count;
extern const char *__progname;

void dt_register(dt_test *t) { dt_test **p = &tests; while (*p) p = &(*p)->next; *p = t; }
void dt_global(struct dt_about a) { all = a; }

static void say(const char *kind, const char *format, va_list v, const char *more) {
	char b[4000]; int n = snprintf(b, 200, "[%s] ", kind); n += vsnprintf(b + n, 2600, format, v); if (n > 2800) n = 2800;
	for (char *s = b; *s; s++) if (*s == '\n') *s = ' ';
	n += snprintf(b + n, sizeof b - n - 2, "%s", more); if (n > (int)sizeof b - 2) n = sizeof b - 2;
	b[n++] = '\n'; write(1, b, n);
}
void dt_log(const char *kind, const char *format, ...) { int e = errno; va_list v; va_start(v, format); say(kind, format, v, ""); va_end(v); errno = e; }

void dt_check(int ok, int must, int err, const char *how, const char *file, int line, const char *format, ...) {
	int flags = dt_flags; dt_flags = 0; const char *kind = ok ? "PASS" : "FAIL";
	if (flags & DT_EXPECTFAIL) kind = ok ? "UPASS" : "XFAIL"; else if (!ok && flags & DT_MAYFAIL) kind = "MAYFAIL";
	if (*kind == 'F') { failed++; dt_result = T_RESULT_FAIL; } else { passed++; dt_result = T_RESULT_PASS; }
	if (!(ok && flags & DT_QUIET)) {
		char more[1200] = ""; const char *base = strrchr(file, '/'); int n = 0;
		if (!ok || flags & DT_EXPECTFAIL) { n = snprintf(more, 900, " | %s", how); if (n > 899) n = 899; if (flags & DT_ERRNO) n += snprintf(more + n, 200, " | errno %d: %s", err, strerror(err)); snprintf(more + n, 90, " | %s:%d", base ? base + 1 : file, line); }
		va_list v; va_start(v, format); say(kind, format ?: "", v, more); va_end(v);
	}
	if (!ok && must) dt_end();
	errno = err;
}
void dt_skip(const char *format, ...) { va_list v; va_start(v, format); say("SKIP", format, v, ""); va_end(v); if (getpid() == first && !failed) dt_result = T_RESULT_SKIP; dt_end(); }

static void show(char *to, size_t room, const void *p, size_t n, int kind) {
	if (kind == 's') { snprintf(to, room, p ? "\"%s\"" : "NULL", (const char *)p); return; }
	if (kind == 'd') { snprintf(to, room, "%.17g", n == 4 ? *(float *)p : *(double *)p); return; }
	uint64_t x = 0; memcpy(&x, p, n > 8 ? 8 : n);
	if (kind == 'p') { snprintf(to, room, "%#llx", x); return; }
	int64_t s = n == 1 ? (int8_t)x : n == 2 ? (int16_t)x : n == 4 ? (int32_t)x : (int64_t)x;
	if (s >= -9 && s <= 9) snprintf(to, room, "%lld", s); else snprintf(to, room, "%lld (%#llx)", s, x);
}
const char *dt_how(const char *l, const char *op, const char *r, const void *a, size_t na, int ka, const void *b, size_t nb, int kb) {
	static __thread char out[900]; char x[300], y[300] = ""; int e = errno; show(x, sizeof x, a, na, ka); if (kb) show(y, sizeof y, b, nb, kb);
	snprintf(out, sizeof out, "%.160s %s %.160s: %s%s%s", l, op, r, x, kb ? " and " : "", y); errno = e; return out;
}
const char *dt_mach(const char *l, const char *r, long a, long b) {
	static __thread char out[700]; snprintf(out, sizeof out, "%.200s == %.60s: %#lx (%s), wanted %#lx", l, r, a, mach_error_string((mach_error_t)a), b); return out;
}

void dt_atend(void (*f)(void)) { if (end_count < 32) ends[end_count++] = f; }
void dt_end(void) {
	static _Atomic int ending;
	if (getpid() != first) _exit(failed ? 1 : 0);  // a child of the test: its lines are said, the end is the parent's
	if (atomic_exchange(&ending, 1)) for (;;) pause();
	while (end_count) ends[--end_count]();
	fflush(NULL);
	dt_log("END", "%s %s", dt_name, failed ? "FAIL" : dt_result == T_RESULT_SKIP ? "SKIP" : "PASS"); exit(failed ? 1 : 0);
}
static dt_test *find(const char *name) { const char *point = strrchr(name, '.'); if (point) name = point + 1; for (dt_test *t = tests; t; t = t->next) if (!strcmp(t->name, name)) return t; return NULL; }
static void perform(dt_test *t, int n, char *const *a) {
	struct dt_about *m = &t->about; dt_name = t->name; const char *variable = m->variable ?: all.variable; size_t size = 8; int64_t value = 0;
	if (!t->helper) {
		if (!m->enabled || !all.enabled) dt_skip("turned off for this kind of machine");
		if (m->bootargs || all.bootargs) dt_skip("needs a kernel started with other arguments");
		if (variable && (sysctlbyname(variable, &value, &size, NULL, 0) || (value == m->value) != m->equal)) dt_skip("only where %s is %s%ld", variable, m->equal ? "" : "not ", m->value);
		if ((m->asroot ?: all.asroot) > 0 && geteuid()) dt_skip("only as root");
		if (m->expectfail) dt_flags |= DT_EXPECTFAIL;
	}
	t->run(n, a); dt_end();
}
int main(int n, char **a) {
	first = getpid(); setvbuf(stdout, NULL, _IOLBF, 0);
	if (n > 1 && !strcmp(a[1], "-l")) { for (dt_test *t = tests; t; t = t->next) printf("%s\t%s\t%d\t%d\t%s\n", t->helper ? "helper" : "test", t->name, t->about.timeout ?: all.timeout, t->about.asroot ?: all.asroot, t->what ?: ""); return 0; }
	dt_test *t = tests; int rest = 1;
	if (n > 2 && !strcmp(a[1], "-n")) { t = find(a[2]); rest = 3; } else while (t && t->helper) t = t->next;
	if (!t) { printf("[FAIL] no such test: %s\n", n > 2 ? a[2] : ""); return 2; }
	if (rest < n && !strcmp(a[rest], "--")) rest++;
	// The system's libraries read their variables when a program starts: start again with those the test asks for
	const char *env = t->about.env ?: all.env, *is = env ? strchr(env, '=') : NULL;
	if (is) { char name[200], path[1100]; uint32_t size = sizeof path; snprintf(name, sizeof name, "%.*s", (int)(is - env), env); const char *now = getenv(name);
		if ((!now || strcmp(now, is + 1)) && !_NSGetExecutablePath(path, &size)) { setenv(name, is + 1, 1); execv(path, a); } }
	perform(t, n - rest, a + rest);
}

// ---- utilities
const char *dt_tmpdir(void) { static char d[1100]; if (!*d) { snprintf(d, sizeof d, "%s/dt-%d", getenv("TMPDIR") ?: "/tmp", first ?: getpid()); mkdir(d, 0777); } return d; }
const char *dt_resultfile(const char *name) { static char f[1300]; snprintf(f, sizeof f, "%s/%s", dt_tmpdir(), name); return f; }
int dt_ncpu(void) { int x = 1; size_t n = 4; sysctlbyname("hw.ncpu", &x, &n, NULL, 0); return x; }
bool dt_64_bit_kernel(void) { return true; }
uint64_t dt_nanoseconds(void) { static mach_timebase_info_data_t t; if (!t.denom) mach_timebase_info(&t); return mach_absolute_time() * t.numer / t.denom; }
void dt_print_hex_dump(const uint8_t *b, size_t n) { for (size_t i = 0; i < n; i += 16) { char l[80]; int k = 0; for (size_t j = i; j < i + 16 && j < n; j++) k += snprintf(l + k, 4, "%02x ", b[j]); dt_log("LOG", "%04zx %s", i, l); } }
static struct { const char *name; uint64_t at; } timers[16];
void dt_timer_start(const char *name) { for (int i = 0; i < 16; i++) if (!timers[i].name || !strcmp(timers[i].name, name)) { timers[i].name = name; timers[i].at = dt_nanoseconds(); return; } }
double dt_timer_stop(const char *name) { uint64_t now = dt_nanoseconds(); for (int i = 0; i < 16; i++) if (timers[i].name && !strcmp(timers[i].name, name)) return (now - timers[i].at) / 1e9; return 0; }

static int start(pid_t *pid, char **argv, bool suspended, const char *out, const char *err, int out_fd, int err_fd) {
	posix_spawnattr_t at; posix_spawn_file_actions_t f; posix_spawnattr_init(&at); posix_spawn_file_actions_init(&f);
	if (suspended) posix_spawnattr_setflags(&at, POSIX_SPAWN_START_SUSPENDED);
	if (out) posix_spawn_file_actions_addopen(&f, 1, out, O_WRONLY | O_CREAT | O_APPEND, 0666);
	if (err) posix_spawn_file_actions_addopen(&f, 2, err, O_WRONLY | O_CREAT | O_APPEND, 0666);
	if (out_fd >= 0) posix_spawn_file_actions_adddup2(&f, out_fd, 1);
	if (err_fd >= 0) posix_spawn_file_actions_adddup2(&f, err_fd, 2);
	int e = posix_spawn(pid, argv[0], &f, &at, argv, *_NSGetEnviron()); posix_spawnattr_destroy(&at); posix_spawn_file_actions_destroy(&f);
	if (e) { errno = e; *pid = -1; return -1; } return 0;
}
int dt_launch_tool(pid_t *pid, char **argv, bool suspended, const char *out, const char *err) { return start(pid, argv, suspended, out, err, -1, -1); }
int dt_launch(pid_t *pid, char **argv, bool suspended, const char *out, const char *err) { return start(pid, argv, suspended, out, err, -1, -1); }

typedef struct { int fd; bool (^data)(char *, size_t); bool lines; pthread_t thread; } Reader;
static void *reading(void *p) {
	Reader *r = p; size_t have = 0, room = 65536; char *b = malloc(room + 1); ssize_t n; bool stop = false;
	while (!stop && (n = read(r->fd, b + have, room - have)) != 0) {
		if (n < 0) { if (errno == EINTR) continue; break; }
		have += n; char *s = b, *e = b + have;
		if (r->lines) for (char *q; !stop && (q = memchr(s, '\n', e - s)); s = q + 1) { char keep = q[1]; q[1] = 0; stop = r->data(s, q + 1 - s); q[1] = keep; }
		else { *e = 0; stop = r->data(s, have); s = e; }
		memmove(b, s, have = e - s); if (have == room) b = realloc(b, (room *= 2) + 1);
	}
	if (have && !stop) { b[have] = 0; r->data(b, have); }
	free(b); close(r->fd); return NULL;
}
static Reader *listen_to(int fd, bool lines, bool (^data)(char *, size_t)) { Reader *r = calloc(1, sizeof *r); r->fd = fd; r->lines = lines; r->data = Block_copy(data); pthread_create(&r->thread, NULL, reading, r); return r; }
pid_t dt_launch_tool_pipe(char **argv, bool suspended, dispatch_queue_t queue, dt_pipe_data_handler_t out, dt_pipe_data_handler_t err, dt_buffer_pattern_t pattern, void *context) {
	int o[2] = { -1, -1 }, e[2] = { -1, -1 }; pid_t pid; if (out) { pipe(o); fcntl(o[0], F_SETFD, FD_CLOEXEC); fcntl(o[1], F_SETFD, FD_CLOEXEC); } if (err) { pipe(e); fcntl(e[0], F_SETFD, FD_CLOEXEC); fcntl(e[1], F_SETFD, FD_CLOEXEC); }
	int failed_ = start(&pid, argv, suspended, NULL, NULL, o[1], e[1]); if (out) close(o[1]); if (err) close(e[1]); if (failed_) return -1;
	if (out) { dt_pipe_data_handler_t h = Block_copy(out); listen_to(o[0], pattern == BUFFER_PATTERN_LINE, ^bool(char *s, size_t n) { dt_pipe_data_handler_context_t c = { context, 0 }; return h(s, n, &c); }); }
	if (err) { dt_pipe_data_handler_t h = Block_copy(err); listen_to(e[0], pattern == BUFFER_PATTERN_LINE, ^bool(char *s, size_t n) { dt_pipe_data_handler_context_t c = { context, 0 }; return h(s, n, &c); }); }
	return pid;
}
bool dt_waitpid(pid_t pid, int *status, int *signal, int seconds) {
	int s = 0; uint64_t end = dt_nanoseconds() + (uint64_t)(seconds ?: 3600) * 1000000000ull; if (status) *status = 0; if (signal) *signal = 0;
	for (;;) {
		pid_t p = waitpid(pid, &s, WNOHANG); if (p == pid) break;
		if (p < 0 && errno != EINTR) return false;
		if (dt_nanoseconds() > end) { kill(pid, SIGKILL); waitpid(pid, &s, 0); if (signal) *signal = SIG_DT_TIMEOUT; return false; }
		usleep(2000);
	}
	if (WIFSIGNALED(s)) { if (signal) *signal = WTERMSIG(s); return false; }
	if (status) *status = WEXITSTATUS(s); return WEXITSTATUS(s) == 0;
}
struct dt_spawn_s { pid_t pid; Reader *out, *err; };
dt_spawn_t dt_spawn_create(dispatch_queue_t queue) { return calloc(1, sizeof(struct dt_spawn_s)); }
void dt_spawn(dt_spawn_t s, char *const *argv, void (^out)(char *, size_t), void (^err)(char *, size_t)) {
	int o[2], e[2]; pipe(o); pipe(e); for (int i = 0; i < 2; i++) { fcntl(o[i], F_SETFD, FD_CLOEXEC); fcntl(e[i], F_SETFD, FD_CLOEXEC); }
	int bad = start(&s->pid, (char **)argv, false, NULL, NULL, o[1], e[1]); close(o[1]); close(e[1]); if (bad) { dt_check(0, 1, errno, "", __FILE__, __LINE__, "dt_spawn %s", argv[0]); return; }
	// a line comes without its end
	s->out = listen_to(o[0], true, ^bool(char *l, size_t n) { if (n && l[n - 1] == '\n') l[--n] = 0; if (out) out(l, n); return false; }); s->err = listen_to(e[0], true, ^bool(char *l, size_t n) { if (n && l[n - 1] == '\n') l[--n] = 0; if (err) err(l, n); return false; });
}
void dt_spawn_wait(dt_spawn_t s, bool *exited, bool *signaled, int *status, int *signal) {
	int st = 0; while (waitpid(s->pid, &st, 0) < 0 && errno == EINTR) {}
	pthread_join(s->out->thread, NULL); pthread_join(s->err->thread, NULL);
	if (exited) *exited = WIFEXITED(st); if (signaled) *signaled = WIFSIGNALED(st); if (status) *status = WIFEXITED(st) ? WEXITSTATUS(st) : 0; if (signal) *signal = WIFSIGNALED(st) ? WTERMSIG(st) : 0;
}

// ---- helpers: the other halves of a test, each in a process of its own
struct dt_helper_s { const char *name, *job; char **args; bool forked; pid_t pid; int go; char **env; char at[300], out[300]; };
static dt_helper_t helper(const char *name, const char *job, char **args, bool forked) { dt_helper_t h = calloc(1, sizeof *h); *h = (struct dt_helper_s){ name, job, args, forked, 0, -1, NULL, "", "" }; return h; }
// A forked half begins to exist where it is named, with what the test had then (it may close its own files right after), and to run with dt_run_helpers
dt_helper_t dt_fork_helper(const char *name) {
	dt_helper_t h = helper(name, NULL, NULL, true); dt_test *t = find(name); int p[2]; char c; if (!t) dt_check(0, 1, 0, "", __FILE__, __LINE__, "no helper named %s", name);
	pipe(p); if (!(h->pid = fork())) { close(p[1]); while (read(p[0], &c, 1) < 0 && errno == EINTR) {} close(p[0]); first = getpid(); end_count = 0; perform(t, 0, NULL); }
	close(p[0]); h->go = p[1]; fcntl(p[1], F_SETFD, FD_CLOEXEC); return h;
}
dt_helper_t dt_child_helper(const char *name) { return helper(name, NULL, NULL, false); }
dt_helper_t dt_child_helper_args(const char *name, char **argv) { return helper(name, NULL, argv, false); }
dt_helper_t dt_launchd_helper(const char *plist, const char *name) { return helper(name, plist, NULL, false); }
dt_helper_t dt_launchd_helper_domain(const char *plist, const char *name, void *args, int domain) { return helper(name, plist, args, false); }
dt_helper_t dt_launchd_helper_env(const char *plist, const char *name, void *env) { dt_helper_t h = helper(name, plist, NULL, false); h->env = env; return h; }
// A half that launchd starts, with a service of the job's name: the property list isn't among the open sources, but its name is that of the job and the service
static void quoted(FILE *f, const char *s) { for (; *s; s++) if (*s == '<') fputs("&lt;", f); else if (*s == '&') fputs("&amp;", f); else fputc(*s, f); }
static void launchctl(const char *what, const char *at) { char *a[] = { "/bin/launchctl", (char *)what, (char *)at, NULL }; pid_t p; int st; if (!posix_spawn(&p, a[0], NULL, NULL, a, environ)) waitpid(p, &st, 0); }
static void start_job(dt_helper_t h, const char *self) {
	char label[200]; const char *last = strrchr(h->job, '/'); strlcpy(label, last ? last + 1 : h->job, sizeof label); char *dot = strstr(label, ".plist"); if (dot) *dot = 0;
	snprintf(h->at, sizeof h->at, "/tmp/%s.%d.plist", label, getpid()); snprintf(h->out, sizeof h->out, "/tmp/%s.%d.out", label, getpid()); unlink(h->out);
	FILE *f = fopen(h->at, "w"); if (!f) dt_check(0, 1, errno, "", __FILE__, __LINE__, "%s", h->at);
	fprintf(f, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n<plist version=\"1.0\"><dict><key>Label</key><string>%s</string><key>ProgramArguments</key><array><string>", label);
	quoted(f, self); fprintf(f, "</string><string>-n</string><string>%s</string>", h->name); for (char **x = h->args; x && *x; x++) { fputs("<string>", f); quoted(f, *x); fputs("</string>", f); }
	fputs("</array><key>EnvironmentVariables</key><dict>", f);
	for (char **x = h->env; x && *x; x++) { char *is = strchr(*x, '='); if (!is) continue; fprintf(f, "<key>%.*s</key><string>", (int)(is - *x), *x); quoted(f, is + 1); fputs("</string>", f); }
	fprintf(f, "</dict><key>MachServices</key><dict><key>%s</key><true/></dict><key>RunAtLoad</key><true/><key>StandardOutPath</key><string>%s</string><key>StandardErrorPath</key><string>%s</string></dict></plist>\n", label, h->out, h->out); fclose(f);
	// launchd knows one job of a name: another test of this program with the same one waits its turn (until this process ends)
	char lock[300]; snprintf(lock, sizeof lock, "/tmp/%s.lock", label); int l = open(lock, O_CREAT | O_RDWR | O_CLOEXEC, 0666); if (l >= 0) flock(l, LOCK_EX);
	launchctl("load", h->at);
}
// Its words are read from its file; the last of them say how it ended
static bool end_job(dt_helper_t h, int seconds) {
	char l[4096], end[4096]; int state = 0; snprintf(end, sizeof end, "[END] %s ", h->name);
	for (int i = 0; i < seconds * 10 && !state; i++) {
		FILE *f = fopen(h->out, "r"); while (f && fgets(l, sizeof l, f)) if (!strncmp(l, end, strlen(end))) state = strstr(l, "FAIL") ? 1 : 2; if (f) fclose(f); if (!state) usleep(100000);
	}
	FILE *f = fopen(h->out, "r"); while (f && fgets(l, sizeof l, f)) fputs(l, stdout); if (f) fclose(f); fflush(stdout);
	launchctl("unload", h->at); unlink(h->at); unlink(h->out); if (!state) dt_log("LOG", "%s didn't end under launchd", h->name); return state == 2;
}
void dt_run_helpers(dt_helper_t *some, size_t n, int seconds) {
	char self[4096]; uint32_t size = sizeof self; _NSGetExecutablePath(self, &size); bool bad = false;
	for (size_t i = 0; i < n; i++) {
		if (some[i]->job) { start_job(some[i], self); continue; }
		if (some[i]->forked) { write(some[i]->go, "g", 1); close(some[i]->go); continue; }
		char *a[40] = { self, "-n", (char *)some[i]->name }; int k = 3; for (char **x = some[i]->args; x && *x && k < 38; x++) a[k++] = *x;
		start(&some[i]->pid, a, false, NULL, NULL, -1, -1);
	}
	for (size_t i = 0; i < n; i++) { int st, sig; if (some[i]->job) continue; if (!dt_waitpid(some[i]->pid, &st, &sig, seconds)) { bad = true; dt_log("LOG", "%s ended with %d, signal %d%s", some[i]->name, st, sig, sig == SIG_DT_TIMEOUT ? " (too slow)" : ""); } }
	for (size_t i = 0; i < n; i++) if (some[i]->job && !end_job(some[i], seconds)) bad = true;
	dt_check(!bad, 0, 0, "", __FILE__, __LINE__, "all halves of the test ended well"); dt_end();
}

struct dt_stat_s { char name[200]; const char *unit; int n; double sum; uint64_t since; };
dt_stat_t dt_stat_create(const char *unit, const char *format, ...) { dt_stat_t s = calloc(1, sizeof *s); va_list v; va_start(v, format); vsnprintf(s->name, sizeof s->name, format, v); va_end(v); s->unit = unit; s->since = dt_nanoseconds(); return s; }
bool dt_stat_stable(dt_stat_t s) { return s->n >= 10 && (s->n >= 1000 || dt_nanoseconds() - s->since > 300000000ull); }
void dt_stat_add(dt_stat_t s, double x) { s->n++; s->sum += x; }
int dt_stat_batch_size(dt_stat_t s) { return 10; }
dt_stat_token dt_stat_begin(dt_stat_t s) { return dt_nanoseconds(); }
void dt_stat_end_batch(dt_stat_t s, int n, dt_stat_token t) { dt_stat_add(s, (double)(dt_nanoseconds() - t) / (n ?: 1)); }
double dt_stat_mean(dt_stat_t s) { return s->n ? s->sum / s->n : 0; }
void dt_stat_set_variable(dt_stat_t s, const char *name, double x) {}
void dt_stat_finalize(dt_stat_t s) { dt_log("PERF", "%s %g %s", s->name, dt_stat_mean(s), s->unit); passed++; }

// Some tests ask first for a kernel built for development and give up on one as it is sold, though nothing in them needs it (run.py DEVELOPMENT): for them it is one
int dt_sysctlbyname(const char *name, void *old, size_t *size, void *new, size_t new_size) {
	int e = sysctlbyname(name, old, size, new, new_size); if (!strcmp(name, "kern.development") && old && size && *size >= 4) *(int *)old = 1, e = 0; return e;
}

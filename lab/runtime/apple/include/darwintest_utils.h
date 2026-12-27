// darwintest_utils.h: programs beside the test, measured times and what else the tests take for granted (see darwintest.h)
#ifndef DARWINTEST_UTILS_H
#define DARWINTEST_UTILS_H
#include <darwintest.h>
#include <dispatch/dispatch.h>
#include <mach/mach_time.h>
#include <sys/wait.h>
#ifdef __cplusplus
extern "C" {
#endif
#define SIG_DT_TIMEOUT (-1)
#define TOOL_ARG_MAX 256
#define LAUNCH_SYSTEM_DOMAIN 0
#define LAUNCH_USER_DOMAIN 1
const char *dt_tmpdir(void);
const char *dt_resultfile(const char *name);
int dt_ncpu(void);
bool dt_64_bit_kernel(void);
uint64_t dt_nanoseconds(void);
void dt_print_hex_dump(const uint8_t *bytes, size_t n);
void dt_timer_start(const char *name);
double dt_timer_stop(const char *name);

// ---- a program beside the test
typedef struct { void *data; size_t size; } dt_pipe_data_handler_context_t;
typedef bool (^dt_pipe_data_handler_t)(char *data, size_t size, dt_pipe_data_handler_context_t *context);
typedef enum { BUFFER_PATTERN_NONE, BUFFER_PATTERN_LINE, BUFFER_PATTERN_NULL } dt_buffer_pattern_t;
int dt_launch_tool(pid_t *pid, char **argv, bool suspended, const char *out, const char *err);
int dt_launch(pid_t *pid, char **argv, bool suspended, const char *out, const char *err);
pid_t dt_launch_tool_pipe(char **argv, bool suspended, dispatch_queue_t queue, dt_pipe_data_handler_t out, dt_pipe_data_handler_t err, dt_buffer_pattern_t pattern, void *context);
bool dt_waitpid(pid_t pid, int *status, int *signal, int seconds);  // true: it ended by itself, with 0
typedef struct dt_spawn_s *dt_spawn_t;
dt_spawn_t dt_spawn_create(dispatch_queue_t queue);
void dt_spawn(dt_spawn_t s, char *const *argv, void (^out)(char *line, size_t n), void (^err)(char *line, size_t n));
void dt_spawn_wait(dt_spawn_t s, bool *exited, bool *signaled, int *status, int *signal);

// ---- several halves of one test (T_HELPER_DECL)
typedef struct dt_helper_s *dt_helper_t;
dt_helper_t dt_fork_helper(const char *name);
dt_helper_t dt_child_helper(const char *name);
dt_helper_t dt_child_helper_args(const char *name, char **argv);
dt_helper_t dt_launchd_helper(const char *plist, const char *name);
dt_helper_t dt_launchd_helper_domain(const char *plist, const char *name, void *args, int domain);
dt_helper_t dt_launchd_helper_env(const char *plist, const char *name, void *env);
void dt_run_helpers(dt_helper_t *some, size_t n, int seconds) __dead2;

// ---- measuring. A measurement only counts as done here: how fast is another question (runtime/speed)
typedef struct dt_stat_s *dt_stat_t;
typedef dt_stat_t dt_stat_time_t, dt_stat_thread_cycles_t, dt_stat_thread_instructions_t, dt_stat_thread_cpu_time_t;
typedef uint64_t dt_stat_token;
dt_stat_t dt_stat_create(const char *unit, const char *format, ...);
#define dt_stat_time_create(...) dt_stat_create("ns", __VA_ARGS__)
#define dt_stat_thread_cycles_create(...) dt_stat_create("cycles", __VA_ARGS__)
#define dt_stat_thread_instructions_create(...) dt_stat_create("instructions", __VA_ARGS__)
#define dt_stat_thread_cpu_time_create(...) dt_stat_create("ns", __VA_ARGS__)
bool dt_stat_stable(dt_stat_t s);
void dt_stat_add(dt_stat_t s, double x);
int dt_stat_batch_size(dt_stat_t s);
dt_stat_token dt_stat_begin(dt_stat_t s);
void dt_stat_end_batch(dt_stat_t s, int n, dt_stat_token t);
double dt_stat_mean(dt_stat_t s);
void dt_stat_finalize(dt_stat_t s);
void dt_stat_set_variable(dt_stat_t s, const char *name, double x);
#define _dt_stat_batch_size dt_stat_batch_size
#define dt_stat_set_variable_d dt_stat_set_variable
#define dt_stat_end(s, t) dt_stat_end_batch(s, 1, t)
#define dt_stat_time_begin dt_stat_begin
#define dt_stat_time_end dt_stat_end
#define dt_stat_time_end_batch dt_stat_end_batch
#define dt_stat_thread_cycles_begin dt_stat_begin
#define dt_stat_thread_cycles_end dt_stat_end
#define dt_stat_thread_cycles_end_batch dt_stat_end_batch
#define dt_stat_thread_instructions_begin dt_stat_begin
#define dt_stat_thread_instructions_end dt_stat_end
#define dt_stat_mach_time_add(s, t) dt_stat_add(s, (double)(t))
#define dt_stat_mach_time_add_batch(s, n, t) dt_stat_add(s, (double)(t) / (n))
#define T_STAT_MEASURE(s) for (dt_stat_token dt_t = dt_stat_begin((dt_stat_t)(s)), dt_once = 1; dt_once; dt_once = 0, dt_stat_end((dt_stat_t)(s), dt_t))
#define T_STAT_MEASURE_LOOP(s) while (!dt_stat_stable((dt_stat_t)(s))) T_STAT_MEASURE(s)
#define T_STAT_MEASURE_BATCH(s) while (!dt_stat_stable((dt_stat_t)(s))) for (dt_stat_token dt_t = dt_stat_begin((dt_stat_t)(s)), dt_n = (dt_stat_token)dt_stat_batch_size((dt_stat_t)(s)), dt_i = 0; dt_i <= dt_n; dt_i++) if (dt_i == dt_n) dt_stat_end_batch((dt_stat_t)(s), (int)dt_n, dt_t); else
#ifdef __cplusplus
}
#endif
#endif

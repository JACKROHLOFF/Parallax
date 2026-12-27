// cz.m: the other half of cz.h, and a main that plays many small trials: each is one recorded call with at most one site switched on, in a child process of its own. Included behind the generated program (compat/calls).
//   cz BATCH OUT CASES SHARE SHARES [SEEN]   BATCH: lines "trial<TAB>site<TAB>how<TAB>argument<TAB>case"; OUT: "trial<TAB>case<TAB>answer", appended by all; SEEN: folder for the sites that each case passes (trace)
#include <fcntl.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/time.h>
#include <sys/wait.h>
#import <objc/message.h>
unsigned cz_on; int cz_how; long long cz_whole; double cz_real; unsigned char *cz_seen; static const char *cz_text = ""; static unsigned *cz_list, cz_count; static unsigned cz_kept;

void cz_mark(unsigned id) { if (id >= 1u << 26 || cz_seen[id]) return; cz_seen[id] = 1; cz_list[cz_count++] = id; }

static BOOL cz_word(const char **t, const char *w) { size_t n = strlen(w); if (strncmp(*t, w, n) || ((*t)[n] && (*t)[n] != ' ')) return NO; *t += n; while (**t == ' ') ++*t; return YES; }
static id cz_get(id o, const char *key) { @try { return [o valueForKey:[NSString stringWithUTF8String:key]]; } @catch (id e) { return nil; } }

// numbers in a value of one of these kinds: c s i q C S I Q f d; R range, P two doubles, E four
static double cz_part(char k, const void *p, int i) {
  switch (k) { case 'c': return *(signed char *)p; case 'C': case 'B': return *(unsigned char *)p; case 's': return *(short *)p; case 'S': return *(unsigned short *)p; case 'i': return *(int *)p; case 'I': return *(unsigned *)p; case 'q': return *(long long *)p;
    case 'Q': return (double)*(long long *)p; case 'f': return *(float *)p; case 'd': return *(double *)p; case 'R': return (double)((long long *)p)[i]; case 'P': case 'E': return ((double *)p)[i]; case '@': return *(id *)p != nil; default: return *(void **)p != NULL; }
}
static void cz_put(char k, void *p, int i, double d) {
  switch (k) { case 'c': case 'C': case 'B': *(char *)p = (char)(long long)d; break; case 's': case 'S': *(short *)p = (short)(long long)d; break; case 'i': case 'I': *(int *)p = (int)(long long)d; break; case 'q': case 'Q': *(long long *)p = d >= 9.2e18 ? (long long)(unsigned long long)d : (long long)d; break;
    case 'f': *(float *)p = d; break; case 'd': *(double *)p = d; break; case 'R': ((long long *)p)[i] = (long long)d; break; case 'P': case 'E': ((double *)p)[i] = d; break; }
}
static int cz_parts(char k) { return k == 'E' ? 4 : k == 'R' || k == 'P' ? 2 : 1; }

// VALUE: nil  s:text  array  set  dictionary  self  aN (argument N, aN.1 its second part)  .getter (of self)  1 2 3 4 (numbers)
static void cz_read(const char *t, char k, void *at, struct cz_frame *f) {
  while (*t == ' ') t++;
  if (k == '@') {
    id v = nil;
    if (!strncmp(t, "s:", 2)) v = [NSString stringWithUTF8String:t + 2]; else if (!strncmp(t, "array", 5)) v = [NSArray array]; else if (!strncmp(t, "set", 3)) v = [NSSet set]; else if (!strncmp(t, "dictionary", 10)) v = [NSDictionary dictionary];
    else if (!strncmp(t, "self", 4) && f) v = *(id *)f->self; else if (*t == 'a' && isdigit(t[1]) && f && t[1] - '0' < f->n && f->types[1 + t[1] - '0'] == '@') v = *(id *)f->a[t[1] - '0']; else if (*t == '.' && f) { char b[80]; sscanf(t + 1, "%79[A-Za-z0-9_.]", b); v = cz_get(*(id *)f->self, b); }
    else if (!strncmp(t, "copy a", 6) && f) v = [[*(id *)f->a[t[6] - '0'] copy] autorelease]; else if (isdigit(*t) || *t == '-') v = [NSNumber numberWithDouble:strtod(t, NULL)];
    *(id *)at = v; return;
  }
  if (!strchr("cCsSiIqQfdBRPE", k)) { *(void **)at = NULL; return; }
  for (int i = 0; i < cz_parts(k); i++) {
    double d = 0; char *e = (char *)t;
    if (*t == 'a' && isdigit(t[1]) && f && t[1] - '0' < f->n) { int n = t[1] - '0', p = i; e += 2; if (*e == '.') { p = e[1] - '0'; e += 2; } d = cz_part(f->types[1 + n], f->a[n], p); if (cz_parts(k) > 1 && cz_parts(f->types[1 + n]) == cz_parts(k) && e == t + 2) { cz_put(k, at, i, d); continue; } }
    else if (*t == '.' && f) { char b[80] = ""; int n = 0; sscanf(t + 1, "%79[A-Za-z0-9_]%n", b, &n); e += 1 + n; d = [cz_get(*(id *)f->self, b) doubleValue]; }
    else d = !strncmp(t, "nil", 3) ? 0 : strtod(t, &e);
    cz_put(k, at, i, d); t = e; while (*t == ' ') t++;
  }
}
// A value on its way: another one, or (after ~) a rule for what is there: ~or VALUE (in place of nil)  ~nil (in place of what is empty)  ~copy  ~max N  ~min N  ~add N  ~floor  ~ceil  ~round  ~not  ~neg
static void cz_change(const char *t, char k, void *at) {
  if (k == '@') { id x = *(id *)at; if (cz_word(&t, "or")) { if (!x) cz_read(t, k, at, NULL); } else if (cz_word(&t, "nil")) { if (([x respondsToSelector:@selector(count)] && ![x count]) || ([x respondsToSelector:@selector(length)] && ![(NSString *)x length])) *(id *)at = nil; } else if (cz_word(&t, "copy")) *(id *)at = [[x copy] autorelease]; return; }
  if (!strchr("cCsSiIqQfdBRPE", k)) return;
  char w[12] = ""; int n = 0; sscanf(t, "%11s%n", w, &n); double v = strtod(t + n, NULL);
  for (int i = 0; i < cz_parts(k); i++) { double x = cz_part(k, at, i); cz_put(k, at, i, !strcmp(w, "max") ? (x > v ? x : v) : !strcmp(w, "min") ? (x < v ? x : v) : !strcmp(w, "add") ? x + v : !strcmp(w, "floor") ? floor(x) : !strcmp(w, "ceil") ? ceil(x) : !strcmp(w, "round") ? round(x) : !strcmp(w, "not") ? !x : !strcmp(w, "neg") ? -x : x); }
}
void cz_value(char k, void *at) { unsigned on = cz_on; cz_on = 0; if (*cz_text == '~') cz_change(cz_text + 1, k, at); else cz_read(cz_text, k, at, NULL); cz_on = on; }
void *cz_object(unsigned id, const void *o) { if (!cz_v(id)) return (void *)o; void *r; cz_value('@', &r); return r; }

// PLACE at the start of a method: [if TERM OP TERM [and TERM OP TERM]] ret VALUE | raise NAME | skip;  at its end: post KEY VALUE
static BOOL cz_holds(const char **t, struct cz_frame *f) {
  double v[2]; char op[3] = "";
  for (int s = 0; s < 2; s++) {
    while (**t == ' ') ++*t;
    int n = 0; char b[90] = ""; sscanf(*t, "%89s%n", b, &n); cz_read(b, 'd', &v[s], f); *t += n; if (!s) { while (**t == ' ') ++*t; sscanf(*t, "%2s%n", op, &n); *t += n; }
  }
  while (**t == ' ') ++*t;
  BOOL r = !strcmp(op, "<") ? v[0] < v[1] : !strcmp(op, "<=") ? v[0] <= v[1] : !strcmp(op, ">") ? v[0] > v[1] : !strcmp(op, ">=") ? v[0] >= v[1] : !strcmp(op, "==") ? v[0] == v[1] : v[0] != v[1];
  return cz_word(t, "and") ? cz_holds(t, f) && r : r;
}
int cz_enter(struct cz_frame *f, void *r) {
  unsigned on = cz_on; const char *t = cz_text; int done = 0;
  if (!strncmp(t, "post ", 5)) return 0;
  cz_on = 0;
  if (!cz_word(&t, "if") || cz_holds(&t, f)) {
    if (cz_word(&t, "raise")) { cz_on = on; [NSException raise:[NSString stringWithUTF8String:t] format:@"cz"]; }
    if (cz_word(&t, "ret")) { if (r) { if (*t) cz_read(t, f->types[0], r, f); else memset(r, 0, strchr("cCB", f->types[0]) ? 1 : strchr("sS", f->types[0]) ? 2 : strchr("iIf", f->types[0]) ? 4 : f->types[0] == 'E' ? 32 : strchr("RP", f->types[0]) ? 16 : 8); } done = 1; }
  }
  cz_on = on; return done;
}
void cz_leave(struct cz_frame *f) {
  if (__builtin_expect(cz_on != f->id || !f->self || strncmp(cz_text, "post ", 5), 1)) return;
  cz_on = 0; id o = *(id *)f->self; const char *t = cz_text + 5; if (cz_word(&t, "if") && !cz_holds(&t, f)) { cz_on = f->id; return; }
  char key[90] = ""; int n = 0; sscanf(t, "%89s%n", key, &n); t += n; if (!o) return;
  @try {
    char name[100]; snprintf(name, 100, "set%c%s:", toupper(key[0]), key + 1); SEL s = sel_registerName(name); NSMethodSignature *g = [o respondsToSelector:s] ? [o methodSignatureForSelector:s] : nil;
    if (g) {
      const char *y = skip([g getArgumentTypeAtIndex:2]); char k = strstr(y, "_NSRange") == y + 1 ? 'R' : strstr(y, "CGRect") == y + 1 ? 'E' : *y == '{' ? 'P' : *y == '#' ? '@' : *y == 'l' ? 'q' : *y == 'L' ? 'Q' : *y; char v[128] = {0}; cz_read(t, k, v, f);
      NSInvocation *c = [NSInvocation invocationWithMethodSignature:g]; [c setSelector:s]; [c setArgument:v atIndex:2]; [c invokeWithTarget:o];
    }
  } @catch (id e) { }
  cz_on = f->id;
}

static char **cz_cases; static long cz_most;
static void cz_play(char *line, int out, const char *trial, long id) {
  char *f[24]; int n = 0; for (char *p = line; p && n < 24; n++) { f[n] = p; if ((p = strchr(p, '\t'))) *p++ = 0; }
  NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init]; NSString *said;
  @try { said = result(f, n); } @catch (NSException *e) { said = [e isKindOfClass:[NSException class]] ? [@"raises " stringByAppendingString:[e name]] : @"throws"; }
  unsigned on = cz_on; cz_on = 0; unsigned char *seen = cz_seen; cz_seen = NULL; (void)on; const char *u = [said UTF8String]; size_t z = strlen(u) + 80; char *b = malloc(z); int k = snprintf(b, z, "%s\t%ld\t%s\n", trial, id, u); write(out, b, k); cz_seen = seen; (void)pool;
}

// Several children side by side: one that waits for something that never comes costs no time. Lines of the batch that follow each other with the same switch are played in one child (CZ_TOGETHER, most of them: starting a child costs
// more than a call); when one ends it, the rest go on in another.
typedef struct { unsigned site; int how; const char *text, *trial; long id; } cz_line;
static cz_line *lines; static long all; static struct { pid_t pid; long at, end; double since; } running[64]; static int busy; static double cz_limit; static volatile long *cz_place; static struct { long at, end; } *again; static long agains;
static double cz_now(void) { struct timeval t; gettimeofday(&t, NULL); return t.tv_sec + t.tv_usec / 1e6; }
static void cz_alarm(double limit) {
  struct itimerval t; memset(&t, 0, sizeof t); /* the gap behind tv_usec has to be 0 as well */ t.it_value.tv_sec = (long)limit; t.it_value.tv_usec = (int)((limit - (long)limit) * 1e6); setitimer(ITIMER_REAL, &t, NULL);
  t.it_value.tv_sec = (long)(limit / 3); t.it_value.tv_usec = (int)((limit / 3 - (long)(limit / 3)) * 1e6); setitimer(ITIMER_PROF, &t, NULL);
}
static void cz_reap(int out) {
  int s = 0; pid_t c; useconds_t rest = 100;
  while ((c = waitpid(-1, &s, WNOHANG)) == 0) {  // what doesn't hear the alarm either is ended from here
    usleep(rest); if (rest < 2000) rest += 100;
    double now = cz_now(); for (int k = 0; k < 64; k++) if (running[k].pid && now - running[k].since > (cz_limit + .3) * (running[k].end - running[k].at)) { kill(running[k].pid, SIGKILL); running[k].since = now + 1e6; }
  }
  if (c < 0) { if (errno != EINTR) busy = 0; return; }
  for (int k = 0; k < 64; k++) if (running[k].pid == c) {
    running[k].pid = 0; busy--; if (!s) return;
    long i = cz_place[k]; char b[200]; int g = WIFSIGNALED(s) ? WTERMSIG(s) : 0; int n = snprintf(b, 200, g == SIGALRM || g == SIGPROF || g == SIGKILL ? "%s\t%ld\tno end\n" : g ? "%s\t%ld\tends (%d)\n" : "%s\t%ld\tends (code %d)\n", lines[i].trial, lines[i].id, g ? g : WEXITSTATUS(s)); write(out, b, n);
    if (i + 1 < running[k].end) { again[agains].at = i + 1; again[agains++].end = running[k].end; }
    return;
  }
}

int main(int argc, char **argv) {
  if (argc < 6) return 2;
  int most = getenv("CZ_MOST") ? atoi(getenv("CZ_MOST")) : 8, together = getenv("CZ_TOGETHER") ? atoi(getenv("CZ_TOGETHER")) : 1;
  int share = atoi(argv[4]), shares = atoi(argv[5]); const char *trace = argc > 6 && *argv[6] ? argv[6] : NULL; double limit = getenv("CZ_LIMIT") ? atof(getenv("CZ_LIMIT")) : 1.5; int shown = getenv("CZ_SHOWN") ? 1 : 0;
  cz_limit = limit; setenv("TZ", "UTC", 1); tzset(); NSAutoreleasePool *outer = [[NSAutoreleasePool alloc] init]; (void)outer; [NSTimeZone setDefaultTimeZone:[NSTimeZone timeZoneForSecondsFromGMT:0]];
#ifdef LAB_APPKIT
  [NSApplication sharedApplication];
#endif
  char *line = NULL; size_t room = 0; long max = 0; FILE *in = fopen(argv[3], "r"); if (!in) return 2;
  cz_cases = calloc(sizeof(char *), max = 1 << 18); while (getline(&line, &room, in) > 0) { line[strcspn(line, "\n")] = 0; long i = atol(line); if (i < max) cz_cases[i] = strdup(line); if (i > cz_most) cz_most = i; } fclose(in);
  int out = open(argv[2], O_WRONLY | O_APPEND | O_CREAT, 0644); if (out < 0) return 2;
  in = fopen(argv[1], "r"); if (!in) return 2; long group = -1, inside = 0, has = 0; char *before = strdup("");
  while (getline(&line, &room, in) > 0) {  // the groups are dealt out to the shares in turn
    line[strcspn(line, "\n")] = 0; char *f[5]; int n = 0; char *copy = strdup(line), *same = strdup(strchr(line, '\t') ?: ""); *(strrchr(same, '\t') ?: same) = 0;
    for (char *p = copy; p && n < 5; n++) { f[n] = p; if ((p = strchr(p, '\t'))) *p++ = 0; }
    if (strcmp(same, before) || inside >= together) { group++; inside = 0; free(before); before = same; } else free(same);
    inside++; if (group % shares != share || n < 5) { free(copy); continue; }
    long id = atol(f[4]); if (id > cz_most || !cz_cases[id]) continue;
    if (all == has) lines = realloc(lines, (has = has * 2 + 4096) * sizeof *lines);
    lines[all++] = (cz_line){(unsigned)atol(f[1]), atoi(f[2]), f[3], f[0], id};
  }
  again = calloc(sizeof *again, all + 1); cz_place = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0);
  struct rlimit big = {5ull << 30, 5ull << 30}; int quiet = open("/dev/null", O_WRONLY); if (!shown) dup2(quiet, 2);
  for (long i = 0, x = 0; ; ) {
    long at, end;
    if (x < agains) { at = again[x].at; end = again[x++].end; }
    else if (i < all) { at = i; for (end = i + 1; end < all && end - at < together && lines[end].site == lines[at].site && lines[end].how == lines[at].how && !strcmp(lines[end].text, lines[at].text) && !trace; end++) { } i = end; }
    else if (busy) { cz_reap(out); continue; }
    else break;
    while (busy >= most) cz_reap(out);
    int k = 0; while (running[k].pid) k++;
    cz_place[k] = at; pid_t c = fork();
    if (!c) {
      setrlimit(RLIMIT_AS, &big); cz_alarm(limit); signal(SIGALRM, SIG_DFL); signal(SIGPROF, SIG_DFL);
      if (!shown) { int deadly[] = {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT, SIGTRAP}; for (int k = 0; k < 6; k++) signal(deadly[k], SIG_DFL); }  // no names for a crash: they cost half a second
      long id = lines[at].id;
      if (trace) { cz_seen = mmap(NULL, 1 << 26, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0); char p[400]; snprintf(p, 400, "%s/%ld", trace, id); int k = open(p, O_RDWR | O_CREAT | O_TRUNC, 0644); ftruncate(k, 1 << 22); cz_list = mmap(NULL, 1 << 22, PROT_READ | PROT_WRITE, MAP_SHARED, k, 0); cz_play(cz_cases[id], out, lines[at].trial, id); ftruncate(k, cz_count * 4); _exit(0); }
      cz_text = lines[at].text; cz_whole = strtoll(cz_text, NULL, 10); cz_real = strtod(cz_text, NULL); if (cz_real != (double)cz_whole) cz_whole = (long long)cz_real; cz_how = lines[at].how;
      for (long j = at; j < end; j++) { cz_place[k] = j; if (j > at) cz_alarm(limit); cz_on = lines[at].site; char *own = strdup(cz_cases[lines[j].id]); cz_play(own, out, lines[j].trial, lines[j].id); }
      _exit(0);
    }
    if (c < 0) { usleep(10000); again[agains].at = at; again[agains++].end = end; if (agains > all) break; continue; }
    running[k].pid = c; running[k].at = at; running[k].end = end; running[k].since = cz_now(); busy++;
  }
  _exit(0);
}

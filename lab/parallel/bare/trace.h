// trace.h, part of bare.cpp: which of the guest's functions ran. BARE_TRACE=PREFIX puts a trap (int3) on the first byte of each function of the libraries; the first call of a function takes its trap away and writes it down, so everything after that call runs at full speed.
// A program that prints "@NUMBER" lines (compat/calls) gets one record for each number: the traps are set again at each. PREFIX.PID: lines "f INDEX NAME" (only functions that ran), "r NUMBER INDEX..." in the order of their first call; number -1 is the start.
static vector<std::pair<u64, u32>> traced; static vector<string> tracedName; static u8 *tracedWas; static u32 *hits; static volatile u32 nhits; static const char *traceTo; static long traceCase = -1; static vector<bool> *told; static FILE *traceFile; static int tracePid;

static void traceDump(void) {
    if (!traceTo || !nhits) return; if (tracePid != getpid()) { tracePid = getpid(); traceFile = 0; told = new vector<bool>(traced.size()); }
    if (!traceFile) { traceFile = fopen((string(traceTo) + "." + std::to_string(tracePid)).c_str(), "a"); if (!traceFile) return; }
    u32 n = nhits; for (u32 i = 0; i < n; i++) if (!(*told)[hits[i]]) { (*told)[hits[i]] = true; fprintf(traceFile, "f %u %s\n", hits[i], tracedName[traced[hits[i]].second].c_str()); }
    fprintf(traceFile, "r %ld", traceCase); for (u32 i = 0; i < n; i++) fprintf(traceFile, " %u", hits[i]); fputc('\n', traceFile); fflush(traceFile); nhits = 0;
}
extern "C" void bare_case(long number) {  // the answers before this number belong to the one before; then every trap that was taken away is set again
    if (!traceTo) return; u32 n = nhits; static vector<u32> again; again.assign(hits, hits + n); traceDump(); traceCase = number; for (u32 i : again) *(volatile u8 *)traced[i].first = 0xcc;
}
static bool traceTrap(ucontext_t *c) {
    u64 at = c->uc_mcontext.gregs[REG_RIP] - 1; size_t a = 0, b = traced.size(); while (a < b) { size_t m = (a + b) / 2; if (traced[m].first < at) a = m + 1; else b = m; }
    if (a == traced.size() || traced[a].first != at) return false;
    if (__sync_bool_compare_and_swap((u8 *)at, 0xcc, tracedWas[a])) hits[__sync_fetch_and_add(&nhits, 1)] = a;  // (another thread may have been first: then it only runs on)
    c->uc_mcontext.gregs[REG_RIP] = at; return true;
}
static void traceStart(void) {
    if (!(traceTo = getenv("BARE_TRACE"))) return;
    for (Image *im : images) { if (!im->linked.empty() || im == images.back() || im->name.find("trampolines") != string::npos) continue;  // (the program itself isn't Darling's; trampolines are copied as they stand)
        for (Obj *o : im->objs) { string file = o->path.substr(o->path.rfind('/') + 1); for (u32 i = 0; i < o->nsyms; i++) { Sym &s = o->syms[i]; if (s.type & 0xe0 || (s.type & 0xe) != 0xe || !o->value[i]) continue; Out *u = o->out[s.sect - 1];
            if (u && u->name == "__text" && o->names[s.name] != 'L' && o->names[s.name] != 'l') { traced.push_back({o->value[i], (u32)tracedName.size()}); tracedName.push_back(file + "\t" + (o->names + s.name)); } } } }
    std::sort(traced.begin(), traced.end()); traced.erase(std::unique(traced.begin(), traced.end(), [](auto &x, auto &y) { return x.first == y.first; }), traced.end());
    tracedWas = (u8 *)malloc(traced.size()); hits = (u32 *)malloc(traced.size() * 8); told = new vector<bool>(traced.size()); tracePid = getpid();
    for (size_t i = 0; i < traced.size(); i++) { tracedWas[i] = *(u8 *)traced[i].first; *(u8 *)traced[i].first = 0xcc; }
    signal(SIGALRM, [](int) { traceDump(); signal(SIGALRM, SIG_DFL); raise(SIGALRM); });
}

// Linked Mach-O files (an app's program, its own frameworks): laid into memory as dyld does. Part of bare.cpp, which has the types and tables. x86_64 only.
// Fixups: chained (LC_DYLD_CHAINED_FIXUPS, formats 2 and 6) and the older opcode streams; every symbol is bound at the start. Unwinding: __eh_frame is copied, and __unwind_info (compact unwind) is written out as ordinary frames.

static u64 uleb(const u8 *&p) { u64 v = 0; int s = 0; u8 b; do { b = *p++; v |= (u64)(b & 127) << s; s += 7; } while (b & 128); return v; }
static int64_t sleb(const u8 *&p) { int64_t v = 0; int s = 0; u8 b; do { b = *p++; v |= (int64_t)(b & 127) << s; s += 7; } while (b & 128); return s < 64 && b & 64 ? v | -(1ll << s) : v; }

static void openLinked(Image *im, const string &path) {
    int f = open(path.c_str(), O_RDONLY); struct stat st; if (f < 0 || fstat(f, &st)) { fprintf(stderr, "bare: %s can't be read\n", path.c_str()); exit(2); }
    u8 *file = (u8 *)mmap(0, st.st_size, PROT_READ, MAP_PRIVATE, f, 0); close(f);
    if (st.st_size > 8 && __builtin_bswap32(*(u32 *)file) == 0xcafebabe) { u32 n = __builtin_bswap32(((u32 *)file)[1]); u32 *a = (u32 *)file + 2; u8 *found = 0; for (u32 i = 0; i < n; i++, a += 5) if (__builtin_bswap32(a[0]) == 0x1000007) found = file + __builtin_bswap32(a[2]); if (found) file = found; }
    Head *h = (Head *)file; if (h->magic != 0xfeedfacf || h->cpu != 0x1000007) { fprintf(stderr, "bare: %s has no part for x86_64\n", path.c_str()); exit(2); }
    im->file = file; u64 lo = ~0ull, hi = 0; auto each = [&](auto what) { u8 *c = file + 32; for (u32 i = 0; i < h->ncmds; i++, c += *(u32 *)(c + 4)) what(*(u32 *)c, c); };
    each([&](u32 cmd, u8 *c) { if (cmd == 0x19) { Segment *g = (Segment *)c; if (!strcmp(g->name, "__PAGEZERO")) return; lo = std::min(lo, g->vmaddr); hi = std::max(hi, g->vmaddr + g->vmsize); if (!strcmp(g->name, "__TEXT")) im->text = g->vmaddr; } });
    u8 *at = take(hi - lo, 16384); im->slide = (u64)at - lo; im->head = (u8 *)(im->text + im->slide);
    each([&](u32 cmd, u8 *c) {
        if (cmd == 0x19) { Segment *g = (Segment *)c; if (!strcmp(g->name, "__PAGEZERO")) return; memcpy((void *)(g->vmaddr + im->slide), file + g->fileoff, g->filesize); im->segments.push_back(g->vmaddr + im->slide);
            Section *s = (Section *)(g + 1); for (u32 i = 0; i < g->nsects; i++, s++) { Out *o = new Out; o->seg = string(s->seg, strnlen(s->seg, 16)); o->name = string(s->sect, strnlen(s->sect, 16)); o->flags = s->flags; o->align = s->align; o->size = s->size; o->at = (u8 *)(s->addr + im->slide); im->outs.push_back(o); im->by.emplace(o->seg + "," + o->name, o); } }
        else if ((cmd & 0x7fffffff) == 0x28) im->entry = im->text + im->slide + *(u64 *)(c + 8);
    });
    // the header in memory says where things lie now, as the generated ones do
    u8 *c = im->head + 32; for (u32 i = 0; i < h->ncmds; i++, c += *(u32 *)(c + 4)) if (*(u32 *)c == 0x19) { Segment *g = (Segment *)c; if (!strcmp(g->name, "__PAGEZERO")) continue; g->vmaddr += im->slide; Section *s = (Section *)(g + 1); for (u32 k = 0; k < g->nsects; k++) s[k].addr += im->slide; }
}

static void trie(Image *im, const u8 *start, const u8 *p, const u8 *end, string so) {
    if (p >= end) return; u64 size = uleb(p); const u8 *next = p + size;
    if (size) { u64 flags = uleb(p); if (!(flags & 8)) { u64 v = uleb(p); global.emplace(so, (flags & 3) == 2 ? v : (u64)im->head + v); } else { uleb(p); string old = (const char *)p; aliases.emplace(so, old.empty() ? so : old); } }
    int n = *next++; while (n--) { string edge = (const char *)next; next += edge.size() + 1; u64 off = uleb(next); trie(im, start, start + off, end, so + edge); }
}

static void defineLinked(Image *im) {
    Head *h = (Head *)im->file; u8 *c = im->file + 32;
    for (u32 i = 0; i < h->ncmds; i++, c += *(u32 *)(c + 4)) {
        u32 cmd = *(u32 *)c, *w = (u32 *)c;
        if (cmd == 2) { Sym *s = (Sym *)(im->file + w[2]); char *names = (char *)im->file + w[4]; Out *code = im->by.count("__TEXT,__text") ? im->by["__TEXT,__text"] : 0;
            for (u32 k = 0; k < w[3]; k++, s++) { if (s->type & 0xe0 || (s->type & 0xe) != 0xe) continue; u64 v = s->value + im->slide; if (code && v >= (u64)code->at && v < (u64)code->at + code->size) places.push_back({v, names + s->name}); if (!(s->type & 1)) continue; if (s->type & 0x10) im->own.emplace(names + s->name, v); else global.emplace(names + s->name, v); } }
        else if ((cmd & 0x7fffffff) == 0x33 && w[3]) trie(im, im->file + w[2], im->file + w[2], im->file + w[2] + w[3], "");
        else if ((cmd & 0x7fffffff) == 0x22 && w[11]) trie(im, im->file + w[10], im->file + w[10], im->file + w[10] + w[11], "");
    }
    if (im->entry && im == images.back()) global["_main"] = im->entry;
}

static void opcodes(Image *im, const u8 *p, const u8 *end, bool lazy, bool weakOnly) {
    string name; bool weak = false; int64_t addend = 0; u64 at = 0; int type = 1; auto bind = [&] { u64 v = name == "dyld_stub_binder" ? 0 : must(im, name, weak || weakOnly); if (weakOnly && !v) return; if (type == 1) *(u64 *)at = v + addend; else *(u32 *)at = v + addend - (type == 3 ? at + 4 : 0); };
    while (p < end) {
        u8 b = *p++; int low = b & 15;
        switch (b >> 4) {
        case 0: if (!lazy) return; break;                                     // done; between lazy entries it means nothing
        case 1: case 3: break; case 2: uleb(p); break;                         // which library: one namespace here
        case 4: name = (const char *)p; p += name.size() + 1; weak = low & 1; break;
        case 5: type = low; break; case 6: addend = sleb(p); break;
        case 7: at = im->segments.at(low - im->zero) + uleb(p); break; case 8: at += uleb(p); break;
        case 9: bind(); at += 8; break; case 10: bind(); at += 8 + uleb(p); break; case 11: bind(); at += 8 + low * 8; break;
        case 12: { u64 n = uleb(p), skip = uleb(p); while (n--) { bind(); at += 8 + skip; } break; }
        default: fprintf(stderr, "bare: a kind of binding that isn't known (%x)\n", b); return;
        }
    }
}

static void rebase(Image *im, const u8 *p, const u8 *end) {
    u64 at = 0; auto times = [&](u64 n, u64 skip) { while (n--) { *(u64 *)at += im->slide; at += 8 + skip; } };
    while (p < end) {
        u8 b = *p++; int low = b & 15; switch (b >> 4) {
        case 0: return; case 1: break; case 2: at = im->segments.at(low - im->zero) + uleb(p); break; case 3: at += uleb(p); break; case 4: at += low * 8; break;
        case 5: times(low, 0); break; case 6: times(uleb(p), 0); break; case 7: times(1, uleb(p)); break; case 8: { u64 n = uleb(p); times(n, uleb(p)); break; } default: return; }
    }
}

static void chains(Image *im, const u8 *d) {
    const u32 *w = (const u32 *)d; const u8 *starts = d + w[1], *imports = d + w[2], *names = d + w[3]; u32 count = w[4], format = w[5]; vector<u64> to(count); vector<int64_t> plus(count);
    for (u32 i = 0; i < count; i++) {
        u32 off; bool weak;
        if (format == 3) { u64 v = *(u64 *)(imports + i * 16); off = v >> 32; weak = v >> 16 & 1; plus[i] = *(int64_t *)(imports + i * 16 + 8); }
        else { u32 v = *(u32 *)(imports + i * (format == 2 ? 8 : 4)); off = v >> 9; weak = v >> 8 & 1; if (format == 2) plus[i] = *(int32_t *)(imports + i * 8 + 4); }
        to[i] = must(im, (const char *)names + off, weak);
    }
    const u32 *s = (const u32 *)starts;
    for (u32 g = 0; g < s[0]; g++) {
        if (!s[1 + g]) continue; const u8 *q = starts + s[1 + g]; u32 page = *(uint16_t *)(q + 4), kind = *(uint16_t *)(q + 6); u64 seg = *(u64 *)(q + 8); u32 pages = *(uint16_t *)(q + 20); const uint16_t *first = (const uint16_t *)(q + 22);
        if (kind != 2 && kind != 6) { fprintf(stderr, "bare: %s: chains of kind %u aren't known\n", im->name.c_str(), kind); exit(2); }
        for (u32 i = 0; i < pages; i++) { if (first[i] == 0xffff) continue; u8 *p = im->head + seg + (u64)i * page + first[i];
            for (;;) { u64 v = *(u64 *)p; u32 next = v >> 51 & 0xfff; if (v >> 63) { u32 n = v & 0xffffff; *(u64 *)p = to[n] ? to[n] + (v >> 24 & 0xff) + plus[n] : 0; } else { u64 t = v & 0xfffffffffull; *(u64 *)p = (kind == 2 ? t + im->slide : (u64)im->head + t) | (v >> 36 & 0xff) << 56; } if (!next) break; p += next * 4; } }
    }
}

static void fixLinked(Image *im) {
    Head *h = (Head *)im->file; u8 *c = im->file + 32; im->zero = 0; for (u32 i = 0; i < h->ncmds; i++, c += *(u32 *)(c + 4)) if (*(u32 *)c == 0x19 && !strcmp(((Segment *)c)->name, "__PAGEZERO")) im->zero = 1;
    c = im->file + 32;
    for (u32 i = 0; i < h->ncmds; i++, c += *(u32 *)(c + 4)) {
        u32 cmd = *(u32 *)c & 0x7fffffff, *w = (u32 *)c; u8 *f = im->file;
        if (cmd == 0x34) chains(im, f + w[2]);
        else if (cmd == 0x22) { rebase(im, f + w[2], f + w[2] + w[3]); opcodes(im, f + w[4], f + w[4] + w[5], false, false); opcodes(im, f + w[8], f + w[8] + w[9], true, false); opcodes(im, f + w[6], f + w[6] + w[7], false, true); }
    }
}

// ---- unwinding ----

static void framesLinked(Image *im) {
    auto part = [&](const char *n) { auto i = im->by.find(n); return i == im->by.end() || !i->second->size ? (Out *)0 : i->second; }; vector<u8> out; auto put = [&](auto v) { out.insert(out.end(), (u8 *)&v, (u8 *)&v + sizeof v); };
    if (Out *e = part("__TEXT,__eh_frame")) {  // moved as a whole: distances within it stay, distances out of it change by the way it went
        u8 *to = take(e->size + 8, 16); memcpy(to, e->at, e->size); memset(to + e->size, 0, 8); int64_t went = to - e->at; std::map<u64, std::pair<int, int>> kinds;
        auto fix = [&](u8 *p, int enc) { int size = (enc & 15) == 0 || (enc & 15) == 4 || (enc & 15) == 12 ? 8 : (enc & 15) == 3 || (enc & 15) == 11 ? 4 : 2; if ((enc & 0x70) == 0x10) { if (size == 8) { if (*(int64_t *)p) *(int64_t *)p -= went; } else if (size == 4) { if (*(int32_t *)p) *(int32_t *)p -= went; } } return size; };
        for (u64 a = 0; a + 4 < e->size;) { u32 len = *(u32 *)(to + a); if (!len) break; u32 id = *(u32 *)(to + a + 4); const u8 *p = to + a + 8;
            if (!id) { p++; const char *aug = (const char *)p; p += strlen(aug) + 1; uleb(p); sleb(p); uleb(p); int fde = 0, lsda = 0xff; if (*aug == 'z') { uleb(p); for (const char *x = aug + 1; *x; x++) { if (*x == 'P') { int enc = *p++; p += fix((u8 *)p, enc); } else if (*x == 'L') lsda = *p++; else if (*x == 'R') fde = *p++; } } kinds[a] = {fde, lsda}; }
            else { auto k = kinds[a + 4 - id]; int size = fix((u8 *)p, k.first); p += 2 * size; u64 n = uleb(p); if (n && k.second != 0xff) fix((u8 *)p, k.second); }
            a += len + 4; }
        __register_frame(to);
    }
    Out *u = part("__TEXT,__unwind_info"); if (!u) return; const u32 *w = (const u32 *)u->at; const u32 *common = (const u32 *)(u->at + w[1]), *personalities = (const u32 *)(u->at + w[3]); u32 ncommon = w[2], indexes = w[6]; const u32 *index = (const u32 *)(u->at + w[5]);
    struct Fn { u32 at, enc; }; vector<Fn> all; std::unordered_map<u32, u32> lsda; if (!indexes) return;
    for (u32 i = 0; i + 1 < indexes; i++) {
        const u32 *x = index + 3 * i; for (const u32 *l = (const u32 *)(u->at + x[2]); l < (const u32 *)(u->at + x[5]); l += 2) lsda[l[0]] = l[1];
        if (!x[1]) continue; const u8 *page = u->at + x[1]; u32 kind = *(u32 *)page; const uint16_t *k = (const uint16_t *)(page + 4);
        if (kind == 2) for (u32 n = 0; n < k[1]; n++) { const u32 *e = (const u32 *)(page + k[0]) + 2 * n; all.push_back({e[0], e[1]}); }
        else if (kind == 3) for (u32 n = 0; n < k[1]; n++) { u32 e = ((const u32 *)(page + k[0]))[n], c = e >> 24; all.push_back({x[0] + (e & 0xffffff), c < ncommon ? common[c] : ((const u32 *)(page + k[2]))[c - ncommon]}); }
    }
    u32 last = index[3 * (indexes - 1)]; u64 cie[4]; bool made[4] = {}; auto close = [&](size_t start) { while ((out.size() - start) % 8 != 4) put((u8)0); u32 n = out.size() - start - 4; memcpy(&out[start], &n, 4); };
    for (size_t i = 0; i < all.size(); i++) {
        u32 enc = all[i].enc, mode = enc >> 24 & 15, who = enc >> 28 & 3, end = i + 1 < all.size() ? all[i + 1].at : last; if (!enc || mode == 4 || mode == 0 || end <= all[i].at) continue;
        if (!made[who]) { made[who] = true; cie[who] = out.size(); size_t s = out.size(); put((u32)0); put((u32)0); put((u8)1); const char *aug = who ? "zPL" : "z"; out.insert(out.end(), aug, aug + strlen(aug) + 1); put((u8)1); put((u8)0x78); put((u8)16); put((u8)(who ? 10 : 0)); if (who) { put((u8)0); put(*(u64 *)(im->head + personalities[who - 1])); put((u8)0); } put((u8)0x0c); put((u8)7); put((u8)8); put((u8)0x90); put((u8)1); close(s); }
        size_t s = out.size(); put((u32)0); put((u32)(s + 4 - cie[who])); put((u64)im->head + all[i].at); put((u64)(end - all[i].at)); put((u8)(who ? 8 : 0)); if (who) { auto l = lsda.find(all[i].at); put(l == lsda.end() ? 0ull : (u64)im->head + l->second); }
        static const u8 number[] = {0, 3, 12, 13, 14, 15, 6}; auto saved = [&](int reg, u64 below) { put((u8)(0x80 | number[reg])); put((u8)(below / 8)); };
        if (mode == 1) { put((u8)0x0c); put((u8)6); put((u8)16); saved(6, 16); u32 off = enc >> 16 & 255, regs = enc & 0x7fff; for (int r = 0; r < 5; r++, regs >>= 3) if (regs & 7 && (regs & 7) < 6) saved(regs & 7, 16 + 8 * (off - r)); }
        else { u64 size = (enc >> 16 & 255) * 8; u32 n = enc >> 10 & 7, code = enc & 0x3ff; if (mode == 3) size = *(u32 *)(im->head + all[i].at + (enc >> 16 & 255)) + 8 * (enc >> 13 & 7);
            put((u8)0x0e); for (u64 v = size;;) { u8 b = v & 127; v >>= 7; put((u8)(b | (v ? 128 : 0))); if (!v) break; }
            int perm[6] = {}, reg[6] = {}; static const int factor[7][6] = {{}, {1}, {5, 1}, {20, 4, 1}, {60, 12, 3, 1}, {120, 24, 6, 2, 1}, {120, 24, 6, 2, 1, 0}}; for (u32 r = 0; r < n; r++) if (factor[n][r]) { perm[r] = code / factor[n][r]; code %= factor[n][r]; }
            bool used[7] = {}; for (u32 r = 0; r < n; r++) { int k = 0; for (int x = 1; x < 7; x++) if (!used[x]) { if (k == perm[r]) { reg[r] = x; used[x] = true; break; } k++; } }
            for (u32 r = 0; r < n; r++) saved(reg[r], 8 + 8 * (n - r)); }
        close(s);
    }
    if (out.empty()) return; put((u64)0); u8 *to = take(out.size(), 16); memcpy(to, out.data(), out.size()); __register_frame(to);
}

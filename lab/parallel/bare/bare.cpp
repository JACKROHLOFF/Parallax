// bare: puts the object files of Darling's libraries together in memory, as the linker and dyld would, and runs them in an ordinary Linux process: no build of Darling, no installation, no container.
//   bare LIST [ARGUMENT...]    LIST: a line "= NAME" begins a library, the lines after it are its object files; "alias NAME OLD" gives a second name; "file PATH" instead of objects is a finished Mach-O file, an app's program or framework (linked.h). The last library is the program: its main is called.
// The code is the guest's own, compiled for macOS on x86_64 with Darling's flags. What it asks of the system below (libSystem) is answered by shim.c and glibc, so this proves the logic of the frameworks, not the system.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <fcntl.h>
#include <fstream>
#include <map>
#include <signal.h>
#include <sstream>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <unordered_map>
#include <vector>
#include "bare.h"
using std::string; using std::vector; typedef uint64_t u64; typedef uint32_t u32; typedef uint8_t u8;

struct Head { u32 magic, cpu, sub, type, ncmds, size, flags, reserved; };
struct Segment { u32 cmd, size; char name[16]; u64 vmaddr, vmsize, fileoff, filesize; u32 maxprot, initprot, nsects, flags; };
struct Section { char sect[16], seg[16]; u64 addr, size; u32 offset, align, reloff, nreloc, flags, r1, r2, r3; };
struct Sym { u32 name; u8 type, sect; uint16_t desc; u64 value; };
struct Reloc { int32_t address; u32 info; u32 num() { return info & 0xffffff; } bool pc() { return info >> 24 & 1; } int len() { return info >> 25 & 3; } bool ext() { return info >> 27 & 1; } int type() { return info >> 28; } };

struct Out { string seg, name; u32 flags = 0, align = 0; u64 size = 0; u8 *at = 0; vector<char> fill; };
struct Obj { string path; u8 *file = 0; vector<Section> sects; vector<u8 *> at; vector<Out *> out; vector<u64> off; Sym *syms = 0; u32 nsyms = 0; char *names = 0; vector<u64> value; };
struct Image { string name, first; vector<Obj *> objs; vector<Out *> outs; std::map<string, Out *> by; std::unordered_map<string, u64> own; u8 *head = 0, *tls = 0; u64 tlsSize = 0; string linked; u8 *file = 0; u64 text = 0, slide = 0, entry = 0; vector<u64> segments; int zero = 0; };

static vector<Image *> images; static std::unordered_map<string, u64> global; static std::unordered_map<string, string> aliases; static std::unordered_map<string, u64> gots, stubs;
static u8 *arena, *arenaEnd, *room, *slots; static int verbose = getenv("BARE_VERBOSE") ? atoi(getenv("BARE_VERBOSE")) : 0;
static u64 *gotAt; static u8 *stubAt; static vector<std::pair<u64, string>> places;
static std::unordered_map<string, int> missing;

static u8 *take(u64 size, u64 align) { room = (u8 *)(((u64)room + align - 1) & ~(align - 1)); u8 *p = room; room += size; if (room > slots) { fprintf(stderr, "bare: the room is full\n"); exit(2); } return p; }

extern "C" void bare_absent(const char *name) {
    if (!missing[name]++) fprintf(stderr, "bare: %s is asked for and not there\n", name + (*name == '_'));
    if (getenv("BARE_STRICT")) abort();
}
extern "C" void bare_absent_entry(void);
asm(".globl bare_absent_entry\nbare_absent_entry:\n push %rbp\n mov %rsp,%rbp\n and $-16,%rsp\n mov %r11,%rdi\n call bare_absent\n xor %eax,%eax\n xorps %xmm0,%xmm0\n leave\n ret\n");

static u64 fromHost(const string &n) {
    for (const struct shim *s = &__start_shims; s < &__stop_shims; s++) if (n == s->name) return (u64)s->at;
    if (n[0] != '_') return 0;
    if (void *p = dlsym(RTLD_DEFAULT, n.c_str() + 1)) return (u64)p;
    static vector<void *> libs; static bool tried; if (!tried) { tried = true; for (const char *l : {"libicui18n.so.74", "libicuuc.so.74", "libxml2.so.2", "libz.so.1", "libbz2.so.1.0", "liblzma.so.5", "libuuid.so.1", "libsqlite3.so.0", "libfreetype.so.6", "libpng16.so.16", "libjpeg.so.8", "libtiff.so.6", "libfontconfig.so.1", "libgif.so.7"}) if (void *h = dlopen(l, RTLD_LAZY | RTLD_LOCAL)) libs.push_back(h); }
    for (void *h : libs) { if (void *p = dlsym(h, n.c_str() + 1)) return (u64)p; if (void *p = dlsym(h, (n.substr(1) + "_74").c_str())) return (u64)p; }
    return 0;
}

static u64 find(Image *im, const string &name, bool host = true) {
    if (im) { auto i = im->own.find(name); if (i != im->own.end()) return i->second; }
    auto g = global.find(name); if (g != global.end()) return g->second;
    auto a = aliases.find(name); if (a != aliases.end()) return find(im, a->second, host);
    if (im && !name.compare(0, 8, "section$")) {
        size_t p = name.find('$', 8), q = name.find('$', p + 1); string which = name.substr(8, p - 8), seg = name.substr(p + 1, q - p - 1), sect = name.substr(q + 1); auto o = im->by.find(seg + "," + sect);
        return o == im->by.end() ? 0 : (u64)o->second->at + (which == "end" ? o->second->size : 0);
    }
    if (name == "___dso_handle" || name == "__mh_dylib_header" || name == "__mh_execute_header") return im ? (u64)im->head : 0;
    if (!host) return 0;
    if (u64 h = fromHost(name)) { global[name] = h; return h; }
    if (size_t p = name.find('$'); p != string::npos && p > 1) for (const char *e : {"$NOCANCEL", "$DARWIN_EXTSN", "$DARWIN_EXTSN$NOCANCEL", "$1050", "$INODE64"}) if (!name.compare(p, string::npos, e)) return find(im, name.substr(0, p), host);
    return 0;
}

static u64 trap(const string &name) {  // code that names what is missing when it is called; as data it is a page of zeros behind it
    static std::unordered_map<string, u64> had; if (had.count(name)) return had[name];
    if (verbose > 1) fprintf(stderr, "bare: nobody has %s\n", name.c_str());
    char *n = strdup(name.c_str()); u8 *c = stubAt; stubAt += 32;
    if (!name.compare(0, 13, "_OBJC_CLASS_$") || !name.compare(0, 17, "_OBJC_METACLASS_$") || !name.compare(0, 12, "_OBJC_IVAR_$")) return had[name] = 0;
    c[0] = 0x49; c[1] = 0xbb; memcpy(c + 2, &n, 8); u64 e = (u64)bare_absent_entry; c[10] = 0x48; c[11] = 0xb8; memcpy(c + 12, &e, 8); c[20] = 0xff; c[21] = 0xe0;
    return had[name] = (u64)c;
}
static u64 must(Image *im, const string &name, bool weak) { u64 v = find(im, name); return v || weak ? v : trap(name); }

static u64 got(u64 value, const string &key) { auto i = gots.find(key); if (i != gots.end()) return i->second; *gotAt = value; return gots[key] = (u64)gotAt++; }
static u64 near(u64 target, u64 from, const string &name) {
    int64_t d = target - from; if (d > -0x7ff00000ll && d < 0x7ff00000ll) return target;
    auto i = stubs.find(name); if (i != stubs.end()) return i->second;
    u8 *c = stubAt; stubAt += 16; c[0] = 0xff; c[1] = 0x25; memset(c + 2, 0, 4); memcpy(c + 6, &target, 8); return stubs[name] = (u64)c;
}

static bool wanted(const Section &s) { string g(s.seg, strnlen(s.seg, 16)); return g != "__DWARF" && g != "__LD" && g != "__LLVM"; }

static void read(Image *im, Obj *o) {
    int f = open(o->path.c_str(), O_RDONLY); struct stat st; if (f < 0 || fstat(f, &st)) { fprintf(stderr, "bare: %s can't be read\n", o->path.c_str()); exit(2); }
    o->file = (u8 *)mmap(0, st.st_size, PROT_READ, MAP_PRIVATE, f, 0); close(f); Head *h = (Head *)o->file; if (h->magic != 0xfeedfacf || h->cpu != 0x1000007) { fprintf(stderr, "bare: %s isn't an object for x86_64\n", o->path.c_str()); exit(2); }
    u8 *c = o->file + 32;
    for (u32 i = 0; i < h->ncmds; i++) {
        u32 cmd = *(u32 *)c, size = *(u32 *)(c + 4);
        if (cmd == 0x19) { Segment *g = (Segment *)c; Section *s = (Section *)(g + 1); o->sects.insert(o->sects.end(), s, s + g->nsects); }
        else if (cmd == 2) { u32 *w = (u32 *)c; o->syms = (Sym *)(o->file + w[2]); o->nsyms = w[3]; o->names = (char *)o->file + w[4]; }
        c += size;
    }
    for (Section &s : o->sects) {
        if (!wanted(s)) { o->out.push_back(0); o->off.push_back(0); continue; }
        string g(s.seg, strnlen(s.seg, 16)), n(s.sect, strnlen(s.sect, 16)); Out *&u = im->by[g + "," + n]; if (!u) { u = new Out; u->seg = g; u->name = n; u->flags = s.flags; im->outs.push_back(u); }
        u->align = std::max(u->align, s.align); u->size = (u->size + (1ull << s.align) - 1) & ~((1ull << s.align) - 1); o->out.push_back(u); o->off.push_back(u->size); u->size += s.size;
    }
}

static bool zero(u32 flags) { u32 t = flags & 0xff; return t == 1 || t == 12 || t == 18; }

static void place(Image *im) {
    auto rank = [](Out *o) { int r = o->seg == "__TEXT" ? 0 : o->seg == "__DATA_CONST" ? 1 : o->seg == "__DATA" ? 2 : 3; if (o->name == "__thread_data") return r * 10 + 5; if (o->name == "__thread_bss") return r * 10 + 6; return r * 10 + (zero(o->flags) ? 8 : 0); };
    std::stable_sort(im->outs.begin(), im->outs.end(), [&](Out *a, Out *b) { int x = rank(a), y = rank(b); return x != y ? x < y : a->seg < b->seg; });
    im->head = take(4096 + im->outs.size() * 200, 4096); Head *h = (Head *)im->head; *h = {0xfeedfacf, 0x1000007, 3, im == images.back() ? 2u : 6u, 0, 0, 0x85, 0}; u8 *c = im->head + 32;
    for (size_t i = 0; i < im->outs.size();) {
        Segment *g = (Segment *)c; memset(g, 0, sizeof *g); g->cmd = 0x19; strncpy(g->name, im->outs[i]->seg.c_str(), 16); c += sizeof *g; size_t j = i; u8 *first = 0;
        for (; j < im->outs.size() && im->outs[j]->seg == im->outs[i]->seg; j++) {
            Out *o = im->outs[j]; o->at = take(o->size + (o->name == "__eh_frame" ? 8 : 0), std::max<u64>(1ull << o->align, 8)); if (!o->fill.empty()) memcpy(o->at, o->fill.data(), o->fill.size()); if (!first) first = o->at;
            Section *s = (Section *)c; c += sizeof *s; memset(s, 0, sizeof *s); strncpy(s->sect, o->name.c_str(), 16); strncpy(s->seg, o->seg.c_str(), 16); s->addr = (u64)o->at; s->size = o->name == "__objc_imageinfo" ? 8 : o->size; s->align = o->align; s->flags = o->flags;
        }
        if (!i) first = im->head; g->vmaddr = (u64)first; g->vmsize = room - first; g->maxprot = g->initprot = 7; g->nsects = j - i; g->size = sizeof *g + (j - i) * sizeof(Section); g->fileoff = first - im->head; g->filesize = g->vmsize; h->ncmds++; i = j;
    }
    h->size = c - im->head - 32;
    for (Obj *o : im->objs) for (size_t i = 0; i < o->sects.size(); i++) {
        Out *u = o->out[i]; u8 *at = u ? u->at + o->off[i] : 0; o->at.push_back(at); if (u && !zero(o->sects[i].flags) && o->sects[i].size) memcpy(at, o->file + o->sects[i].offset, o->sects[i].size);
    }
}

static u64 moved(Obj *o, u64 address, int sect = -1) {  // where the byte lies now that the object file has at this address
    if (sect >= 0) return o->at[sect] ? (u64)o->at[sect] + (address - o->sects[sect].addr) : 0;
    for (size_t i = 0; i < o->sects.size(); i++) if (o->at[i] && address >= o->sects[i].addr && address < o->sects[i].addr + std::max<u64>(o->sects[i].size, 1)) return moved(o, address, i);
    for (size_t i = 0; i < o->sects.size(); i++) if (o->at[i] && address == o->sects[i].addr + o->sects[i].size) return moved(o, address, i);
    return 0;
}

static void define(Image *im, Obj *o) {
    o->value.assign(o->nsyms, 0);
    for (u32 i = 0; i < o->nsyms; i++) {
        Sym &s = o->syms[i]; if (s.type & 0xe0) continue; int t = s.type & 0xe; bool ext = s.type & 1; string n(o->names + s.name); u64 v = 0;
        if (t == 0xe) v = moved(o, s.value, s.sect - 1); else if (t == 2) v = s.value; else if (t == 0 && ext && s.value) {
            if (global.count(n)) continue; v = (u64)take(s.value, 1ull << std::max(3, s.desc >> 8 & 15)); memset((void *)v, 0, s.value);
        } else continue;
        o->value[i] = v; if (!ext) continue;
        if (s.type & 0x10) im->own.emplace(n, v); else if (!global.emplace(n, v).second && !(s.desc & 0x80) && verbose) fprintf(stderr, "bare: %s is there twice, also in %s\n", n.c_str(), o->path.c_str());
    }
}

static void name(Image *im, Obj *o) { for (u32 i = 0; i < o->nsyms; i++) { Sym &s = o->syms[i]; if (s.type & 0xe0 || (s.type & 0xe) != 0xe || !o->value[i]) continue; Out *u = o->out[s.sect - 1]; if (u && u->name == "__text" && o->names[s.name] != 'L' && o->names[s.name] != 'l') places.push_back({o->value[i], o->names + s.name}); } }

static u64 symbol(Image *im, Obj *o, u32 n, string *name = 0) {
    Sym &s = o->syms[n]; string x(o->names + s.name); if (name) *name = x;
    if (!(s.type & 1)) return o->value[n];
    return must(im, x, s.desc & 0x40);
}

static void relocate(Image *im, Obj *o) {
    for (size_t k = 0; k < o->sects.size(); k++) {
        Section &sec = o->sects[k]; if (!o->at[k]) continue; Reloc *r = (Reloc *)(o->file + sec.reloff);
        bool eh = !strncmp(sec.sect, "__eh_frame", 16) && sec.size; vector<bool> done(eh ? sec.size + 8 : 0);
        for (u32 i = 0; i < sec.nreloc; i++, r++) {
            u8 *p = o->at[k] + r->address; u64 P = (u64)p, oldP = sec.addr + r->address; if (eh) done[r->address] = true; int t = r->type(); string n;
            if (t == 5) {  // the difference of two places
                Reloc *q = r + 1; i++; auto shift = [&](Reloc *x) { return x->ext() ? symbol(im, o, x->num()) : (u64)o->at[x->num() - 1] - o->sects[x->num() - 1].addr; };
                u64 d = shift(q) - shift(r); if (r->len() == 3) *(u64 *)p += d; else *(u32 *)p += (u32)d; r++; continue;
            }
            if (t == 0) {
                u64 v; if (r->ext()) v = symbol(im, o, r->num()); else v = (u64)o->at[r->num() - 1] - o->sects[r->num() - 1].addr;
                if (r->len() == 3) *(u64 *)p += v; else *(u32 *)p += (u32)v; continue;
            }
            int more = t == 6 ? 1 : t == 7 ? 2 : t == 8 ? 4 : 0; int32_t &d = *(int32_t *)p; u64 to;
            if (r->ext()) {
                u64 v = symbol(im, o, r->num(), &n);
                string key = o->syms[r->num()].type & 1 ? (im->own.count(n) ? im->name + ":" + n : n) : o->path + ":" + n + ":" + std::to_string(r->num());
                if (t == 3 || t == 4 || t == 9) v = got(v, key); else if (t == 2) v = near(v, P, key);
                to = v + d - (P + 4);
                if (t != 2 && t != 3 && t != 4 && t != 9 && ((int64_t)to > 0x7fffffffll || (int64_t)to < -0x7fffffffll) && v) { if (verbose || !missing[n]++) fprintf(stderr, "bare: %s is too far away for %s\n", n.c_str(), o->path.c_str()); }
            } else to = moved(o, oldP + 4 + more + d, r->num() - 1) - (P + 4 + more);
            d = (int32_t)to;
        }
        if (eh) for (u64 a = 0; a + 4 < sec.size;) {  // the assembler has filled in the distances from the frames to their code by itself
            u32 len; memcpy(&len, o->at[k] + a, 4); if (!len) { a += 4; continue; } u32 cie; memcpy(&cie, o->at[k] + a + 4, 4);
            if (cie) {
                u64 at = a + 8; if (!done[at]) { u64 v; memcpy(&v, o->at[k] + at, 8); u64 target = moved(o, sec.addr + at + v); v = target - (u64)(o->at[k] + at); memcpy(o->at[k] + at, &v, 8); }
                u8 *ciep = o->at[k] + a + 4 - cie; const char *aug = (const char *)ciep + 9; u64 l = a + 24; int alen = o->at[k][l++];
                if (strchr(aug, 'L') && alen >= 8 && !done[l]) { u64 v; memcpy(&v, o->at[k] + l, 8); if (v) { u64 target = moved(o, sec.addr + l + v); v = target - (u64)(o->at[k] + l); memcpy(o->at[k] + l, &v, 8); } }
            }
            a += len + 4;
        }
    }
}

extern "C" void __register_frame(void *);
#include "linked.h"

extern "C" void bare_tlv_entry(void);
asm(".globl bare_tlv_entry\nbare_tlv_entry:\n push %rbp\n mov %rsp,%rbp\n push %rdi\n push %rsi\n push %rdx\n push %rcx\n push %r8\n push %r9\n push %r10\n push %r11\n and $-16,%rsp\n sub $256,%rsp\n"
    " movaps %xmm0,0(%rsp)\n movaps %xmm1,16(%rsp)\n movaps %xmm2,32(%rsp)\n movaps %xmm3,48(%rsp)\n movaps %xmm4,64(%rsp)\n movaps %xmm5,80(%rsp)\n movaps %xmm6,96(%rsp)\n movaps %xmm7,112(%rsp)\n"
    " movaps %xmm8,128(%rsp)\n movaps %xmm9,144(%rsp)\n movaps %xmm10,160(%rsp)\n movaps %xmm11,176(%rsp)\n movaps %xmm12,192(%rsp)\n movaps %xmm13,208(%rsp)\n movaps %xmm14,224(%rsp)\n movaps %xmm15,240(%rsp)\n"
    " call bare_tlv\n"
    " movaps 0(%rsp),%xmm0\n movaps 16(%rsp),%xmm1\n movaps 32(%rsp),%xmm2\n movaps 48(%rsp),%xmm3\n movaps 64(%rsp),%xmm4\n movaps 80(%rsp),%xmm5\n movaps 96(%rsp),%xmm6\n movaps 112(%rsp),%xmm7\n"
    " movaps 128(%rsp),%xmm8\n movaps 144(%rsp),%xmm9\n movaps 160(%rsp),%xmm10\n movaps 176(%rsp),%xmm11\n movaps 192(%rsp),%xmm12\n movaps 208(%rsp),%xmm13\n movaps 224(%rsp),%xmm14\n movaps 240(%rsp),%xmm15\n"
    " lea -64(%rbp),%rsp\n pop %r11\n pop %r10\n pop %r9\n pop %r8\n pop %rcx\n pop %rdx\n pop %rsi\n pop %rdi\n pop %rbp\n ret\n");
extern "C" void *bare_tlv(u64 *d) {
    static thread_local std::unordered_map<Image *, u8 *> mine; Image *im = (Image *)d[1]; u8 *&b = mine[im]; if (!b) { b = (u8 *)calloc(1, im->tlsSize + 64); Out *x = im->by["__DATA,__thread_data"]; if (x && x->size) memcpy(b + (x->at - im->tls), x->at, x->size); }
    return b + d[2];
}

static void threadVariables(Image *im) {
    Out *v = im->by.count("__DATA,__thread_vars") ? im->by["__DATA,__thread_vars"] : 0; if (!v) return; Out *a = im->by.count("__DATA,__thread_data") ? im->by["__DATA,__thread_data"] : 0, *b = im->by.count("__DATA,__thread_bss") ? im->by["__DATA,__thread_bss"] : 0;
    im->tls = a && a->size ? a->at : b ? b->at : 0; u8 *end = b && b->size ? b->at + b->size : a ? a->at + a->size : 0; im->tlsSize = end - im->tls;
    for (u64 *d = (u64 *)v->at; (u8 *)d < v->at + v->size; d += 3) { d[0] = (u64)bare_tlv_entry; d[1] = (u64)im; if (im->linked.empty()) d[2] -= (u64)im->tls; }
}

extern "C" {
void __register_frame(void *);
int bare_image_count(void) { return images.size(); }
const char *bare_image_name(int i) { return i >= 0 && i < (int)images.size() ? images[i]->name.c_str() : 0; }
void *bare_image_head(int i) { return i >= 0 && i < (int)images.size() ? images[i]->head : 0; }
void *bare_lookup(const char *n) { return (void *)find(0, n, false); }
void *bare_section(const void *head, const char *seg, const char *sect, unsigned long *size) {
    for (Image *im : images) if (im->head == head) { auto o = im->by.find(string(seg) + "," + sect); if (o == im->by.end() || !o->second->size) break; if (size) *size = o->second->name == "__objc_imageinfo" ? 8 : o->second->size; return o->second->at; }
    if (size) *size = 0; return 0;
}
const char *bare_where(const void *address, unsigned long *offset, int *image) {
    u64 a = (u64)address; if (a < (u64)arena || a >= (u64)arenaEnd) return 0; auto i = std::upper_bound(places.begin(), places.end(), std::make_pair(a, string("\xff"))); if (i == places.begin()) return 0; --i; if (offset) *offset = a - i->first;
    if (image) { *image = -1; for (size_t k = 0; k < images.size(); k++) if ((u64)images[k]->head <= a) *image = k; } return i->second.c_str();
}
}

#include "trace.h"
static void fault(int sig, siginfo_t *si, void *u) {
    if (sig == SIGTRAP && traceTo && traceTrap((ucontext_t *)u)) return; traceDump();
    ucontext_t *c = (ucontext_t *)u; u64 *bp = (u64 *)c->uc_mcontext.gregs[REG_RBP], ip = c->uc_mcontext.gregs[REG_RIP]; unsigned long off = 0; fprintf(stderr, "bare: signal %d at %p\n", sig, si->si_addr); u64 *top = (u64 *)c->uc_mcontext.gregs[REG_RSP];
    const char *leaf = ip ? bare_where((void *)ip, &off, 0) : 0; if (leaf && strncmp(leaf, "_objc_", 6)) leaf = 0; if (leaf || !ip) { if (leaf) fprintf(stderr, "  %s + %lu\n", leaf, off); const char *n = bare_where((void *)*top, &off, 0); if (n) { fprintf(stderr, "  %s + %lu\n", n, off); ip = 0; } }  // a leaf has no frame: who called it lies on top
    for (int i = 0; i < 24; i++) { const char *n = bare_where((void *)ip, &off, 0); Dl_info d; if (!i && !ip) { } else if (n) fprintf(stderr, "  %s + %lu\n", n, off); else if (dladdr((void *)ip, &d) && d.dli_sname) fprintf(stderr, "  (host) %s\n", d.dli_sname); else fprintf(stderr, "  %p\n", (void *)ip);
        if ((u64)bp < 4096 || (u64)bp & 7 || bp[0] <= (u64)bp) break; ip = bp[1]; bp = (u64 *)bp[0]; }
    if (getenv("BARE_DEEP")) { u64 *q = (u64 *)c->uc_mcontext.gregs[REG_RBP]; const char *was = ""; long same = 0; while ((u64)q > 4096 && !((u64)q & 7) && q[0] > (u64)q) { const char *n = bare_where((void *)q[1], &off, 0); n = n ? n : "?"; if (strcmp(n, was)) { if (same) fprintf(stderr, "    ... %ld times\n", same); fprintf(stderr, "  %s + %lu\n", n, off); same = 0; was = n; } else same++; q = (u64 *)q[0]; } }
    signal(sig, SIG_DFL); raise(sig);
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    on_exit([](int code, void *) { traceDump(); fflush(0); _exit(code); }, 0);  // after the guest's own last acts: its threads still run and must not see this loader's tables go
    // A guest program is a small file whose first line is "#!…/bare @LIST": so it can be started, copied and started again like any other.
    bool script = argv[1][0] == '@' && argc > 2; std::ifstream in(script ? argv[1] + 1 : argv[1]); string l; int skip = script ? 2 : 1;
    while (std::getline(in, l)) {
        if (l.empty() || l[0] == '#') continue;
        if (!l.compare(0, 2, "= ")) { images.push_back(new Image); images.back()->name = l.substr(2); }
        else if (!l.compare(0, 5, "sect ")) { std::istringstream w(l.substr(5)); string g, n, f; w >> g >> n >> f; Image *im = images.back(); Out *u = new Out; u->seg = g; u->name = n; u->align = 4; std::ifstream d(f, std::ios::binary); u->fill.assign(std::istreambuf_iterator<char>(d), {}); u->size = u->fill.size(); im->by[g + "," + n] = u; im->outs.push_back(u); }
        else if (!l.compare(0, 5, "file ")) images.back()->linked = l.substr(5);
        else if (!l.compare(0, 5, "root ")) setenv("BARE_ROOT", l.substr(5).c_str(), 1);
        else if (!l.compare(0, 5, "init ")) images.back()->first = l.substr(5);
        else if (!l.compare(0, 6, "alias ")) { std::istringstream w(l.substr(6)); string a, b; w >> a >> b; aliases[a] = b; }
        else { Obj *o = new Obj; o->path = l; images.back()->objs.push_back(o); }
    }
    if (const char *r = getenv("BARE_ROOT"); script && r) { string s = argv[2]; if (!s.compare(0, strlen(r), r)) s = s.substr(strlen(r)); argv[2] = strdup(s.c_str()); if (s[0] == '/') { setenv("BARE_PROGRAM", argv[2], 1); images.back()->name = s; } }
    u64 size = 1ull << 30; arena = (u8 *)mmap((void *)0x200000000000ull, size, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0); if (arena == MAP_FAILED) { perror("bare: room"); return 2; }
    room = arena; arenaEnd = arena + size; slots = arenaEnd - (64 << 20); gotAt = (u64 *)slots; stubAt = slots + (32 << 20);
    for (Image *im : images) for (Obj *o : im->objs) read(im, o);
    for (Image *im : images) if (im->linked.empty()) place(im); else openLinked(im, im->linked);
    for (Image *im : images) if (im->linked.empty()) { for (Obj *o : im->objs) define(im, o); } else defineLinked(im);
    for (auto &a : aliases) if (!global.count(a.first)) { u64 v = find(0, a.second, false); for (Image *im : images) if (!v && im->own.count(a.second)) v = im->own[a.second]; if (v) global[a.first] = v; }
    for (Image *im : images) if (im->linked.empty()) { for (Obj *o : im->objs) relocate(im, o); } else fixLinked(im);
    for (Image *im : images) for (Obj *o : im->objs) name(im, o);
    if (u64 *v = (u64 *)find(images[0], "_objc_ehtype_vtable", false)) v[4] = v[5] = find(images[0], "__objc_exception_false", false);  // the runtime answers "is it a pointer" with whatever lies in the register; glibc's C++ asks
    std::sort(places.begin(), places.end());
    for (Image *im : images) { threadVariables(im); if (!im->linked.empty()) { framesLinked(im); continue; } auto e = im->by.find("__TEXT,__eh_frame"); if (e != im->by.end() && e->second->size) { memset(e->second->at + e->second->size, 0, 4); __register_frame(e->second->at); } }
    struct sigaction a = {}; a.sa_sigaction = fault; a.sa_flags = SA_SIGINFO | SA_ONSTACK; static char alt[65536]; stack_t s = {alt, 0, sizeof alt}; sigaltstack(&s, 0); for (int x : {SIGSEGV, SIGBUS, SIGILL, SIGABRT, SIGFPE, SIGTRAP}) sigaction(x, &a, 0);
    if (verbose) fprintf(stderr, "bare: %zu images, %ld KB\n", images.size(), (long)(room - arena) >> 10);
    if (getenv("BARE_ONLY_BIND")) return 0;
    traceStart();
    bare_start(argc - skip, argv + skip); unsetenv("BARE_PROGRAM"); unsetenv("BARE_ROOT"); setenv("SCDontUseServer", "1", 0);  // AppKit waits five seconds for the first event of a launch service that isn't here
    if (u64 f = find(0, "__objc_init", false)) ((void (*)(void))f)();
    bare_classes_ready(); bare_xpc_ready();
    for (Image *im : images) {
        bare_image_ready(im->name.c_str(), im->head); if (!im->first.empty()) if (u64 f = find(im, im->first, false)) ((void (*)(void))f)(); if (auto k = im->by.find("__TEXT,__init_offsets"); k != im->by.end()) for (u32 *f = (u32 *)k->second->at; (u8 *)f < k->second->at + k->second->size; f++) ((void (*)(int, char **, char **, char **, void *))(im->head + *f))(argc - skip, argv + skip, environ, (char **)bare_apple, 0);
        auto i = im->by.find("__DATA,__mod_init_func"); if (i == im->by.end()) i = im->by.find("__DATA_CONST,__mod_init_func"); if (i == im->by.end()) continue;
        for (u64 *f = (u64 *)i->second->at; (u8 *)f < i->second->at + i->second->size; f++) { unsigned long o_; const char *w = bare_where((void *)*f, &o_, 0); if (verbose > 1) fprintf(stderr, "bare: starts %s\n", w ? w : "?"); ((void (*)(int, char **, char **, char **, void *))*f)(argc - skip, argv + skip, environ, (char **)bare_apple, 0); }
    }
    u64 m = find(images.back(), "_main", false); if (!m) { fprintf(stderr, "bare: no main\n"); return 2; }
    int code = ((int (*)(int, char **, char **, char **))m)(argc - skip, argv + skip, environ, (char **)bare_apple); fflush(stdout); exit(code);
}

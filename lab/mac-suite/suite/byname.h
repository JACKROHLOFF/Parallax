// byname.h, in the witness: what an app asked for by name and didn't get. "WITNESS no symbol|symbol in its library|library|class|protocol|service|device|value NAME | asked by WHO | WHERE IT IS"
// An app that gets "there is no such thing" goes on, and something else fails later, or nothing is seen to fail at all. Each such question can be judged for an app that
// nobody has recorded on macOS: the thing is in the file that was asked (then the answer is wrong for certain), or macOS has it (names.py knows many), or it is an optional thing.
// 26 December 2026: every Flutter app died because dlsym didn't find a name that is in the app's own file. Nothing we had could say so.
#include <IOKit/IOKitLib.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
#include <servers/bootstrap.h>
#include <sys/sysctl.h>

static uint32_t askedBefore[2048]; static int askedCount; static BOOL askedOff;

static BOOL askedNew(const char *kind, const char *name) {  // each question once; a set without locks: at worst one is told twice
    uint32_t h = 2166136261u; for (const char *p = kind; *p; p++) h = (h ^ (uint8_t)*p) * 16777619u; for (const char *p = name; *p; p++) h = (h ^ (uint8_t)*p) * 16777619u;
    if (!h) h = 1;
    if (__atomic_load_n(&askedCount, __ATOMIC_RELAXED) > 700) return NO;
    for (uint32_t i = h % 2048;; i = (i + 1) % 2048) {
        uint32_t nothing = 0;
        if (__atomic_compare_exchange_n(&askedBefore[i], &nothing, h, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { __atomic_add_fetch(&askedCount, 1, __ATOMIC_RELAXED); return YES; }
        if (nothing == h) return NO;
    }
}

static const char *lastPart(const char *path) { const char *s = path ? strrchr(path, '/') : NULL; return s ? s + 1 : path ?: "?"; }

// The file of the app that has this name among those it gives to others, if there is one. Only looked for when the system said that there is none.
// `handle`: only the file that was asked (0: any of the app's). A handle carries the mode in its lowest bits.
static const char *fileWith(const char *symbol, void *handle) {
    size_t length = strlen(symbol);
    for (uint32_t i = 0; i < _dyld_image_count(); i++) {
        const char *path = _dyld_get_image_name(i); const struct mach_header_64 *h = (const void *)_dyld_get_image_header(i);
        if (!path || !strstr(path, ".app/") || !h || h->magic != MH_MAGIC_64) continue;
        const struct symtab_command *names = NULL; const struct segment_command_64 *link = NULL; const struct load_command *c = (const void *)(h + 1); intptr_t slide = _dyld_get_image_vmaddr_slide(i);
        for (uint32_t k = 0; k < h->ncmds; k++, c = (const void *)((const char *)c + c->cmdsize)) {
            if (c->cmd == LC_SYMTAB) names = (const void *)c;
            if (c->cmd == LC_SEGMENT_64 && !strcmp(((const struct segment_command_64 *)c)->segname, "__LINKEDIT")) link = (const void *)c;
        }
        if (!names || !link) continue;
        const char *base = (const char *)(link->vmaddr + slide - link->fileoff), *texts = base + names->stroff; const struct nlist_64 *n = (const void *)(base + names->symoff);
        for (uint32_t k = 0; k < names->nsyms; k++)
            if ((n[k].n_type & N_EXT) && !(n[k].n_type & (N_STAB | N_PEXT)) && (n[k].n_type & N_TYPE) != N_UNDF && n[k].n_un.n_strx < names->strsize) { const char *t = texts + n[k].n_un.n_strx; if (t[0] != '_' || strncmp(t + 1, symbol, length + 1)) continue;
                if (!handle) return path;
                void *its = dlopen(path, RTLD_LAZY | RTLD_NOLOAD); if (its) dlclose(its);
                if (((uintptr_t)its & ~(uintptr_t)3) == ((uintptr_t)handle & ~(uintptr_t)3)) return path;
                break; }
    }
    return NULL;
}

static void noSuch(const char *kind, const char *name, void *from, const char *where, void *handle) {
    if (askedOff || !name || !*name || strlen(name) > 300 || !askedNew(kind, name)) return;
    int kept = errno; if (!strncmp(kind, "symbol", 6)) where = fileWith(name, handle); void *stack[24]; int n = backtrace(stack, 24); const char *who = NULL, *ours = NULL; Dl_info in;
    if (dladdr(from, &in)) who = in.dli_fname;
    if (who && !strncmp(lastPart(who), "witness", 7)) who = NULL;  // one of these called by another of these: the first of them that isn't is told below
    for (int i = 0; i < n && !who; i++) if (dladdr(stack[i], &in) && in.dli_fname && strncmp(lastPart(in.dli_fname), "witness", 7)) who = in.dli_fname;
    for (int i = 0; i < n && !ours; i++) if (dladdr(stack[i], &in) && in.dli_fname && strstr(in.dli_fname, ".app/")) ours = in.dli_fname;
    const char *asker = NULL; for (int i = 0; i < n && !asker; i++) if (dladdr(stack[i], &in) && in.dli_fname && in.dli_sname && !strstr(in.dli_fname, ".app/") && strncmp(lastPart(in.dli_fname), "witness", 7) && !strstr(in.dli_sname, "Bundle")) { asker = in.dli_sname; if (!strcmp(kind, "resource")) who = in.dli_fname; }  // the system's own function that wanted it
    char text[1100]; int size = snprintf(text, sizeof text, "WITNESS no %s %s | asked by %s%s%s%s%s%s%s\n", kind, name, lastPart(who), ours && ours != who ? " for " : "", ours && ours != who ? lastPart(ours) : "", where ? " | it is in " : "", where ? lastPart(where) : "", asker ? " | in " : "", asker ?: "");
    if (size > 0) write(2, text, size < (int)sizeof text ? size : (int)sizeof text - 1);
    errno = kept;
}

static void *symbolAsked(void *handle, const char *name) {
    if (handle == RTLD_NEXT || handle == RTLD_SELF) __attribute__((musttail)) return dlsym(handle, name);  // these mean the caller, who must stay the caller
    void *found = dlsym(handle, name);
    if (!found) noSuch(handle == RTLD_DEFAULT ? "symbol" : "symbol in its library", name, __builtin_return_address(0), NULL, handle == RTLD_DEFAULT ? NULL : handle);  // two different questions: the first is often only a try
    return found;
}

static void *libraryAsked(const char *path, int mode) {
    if (!path || *path != '/' || (mode & RTLD_NOLOAD)) __attribute__((musttail)) return dlopen(path, mode);  // @rpath and @loader_path mean the caller's
    void *found = dlopen(path, mode);
    if (!found) {
        const char *why = dlerror(); static __thread char kept[400]; strlcpy(kept, why ?: "", sizeof kept); BOOL there = !access(path, F_OK);
        noSuch("library", path, __builtin_return_address(0), there ? path : NULL, NULL);
        if (there) { char text[600]; int n = snprintf(text, sizeof text, "WITNESS library %s is there but: %s\n", lastPart(path), kept); if (n > 0) write(2, text, n < (int)sizeof text ? n : (int)sizeof text - 1); }
        dlopen(path, mode);  // so that the caller's dlerror() still has its answer
    }
    return found;
}

static Class classFromText(NSString *name) { Class c = NSClassFromString(name); if (!c && name) noSuch("class", name.UTF8String, __builtin_return_address(0), NULL, NULL); return c; }
static Class classGot(const char *name) { Class c = objc_getClass(name); if (!c) noSuch("class", name, __builtin_return_address(0), NULL, NULL); return c; }
static Class classLooked(const char *name) { Class c = objc_lookUpClass(name); if (!c) noSuch("class", name, __builtin_return_address(0), NULL, NULL); return c; }
static Protocol *protocolFromText(NSString *name) { Protocol *p = NSProtocolFromString(name); if (!p && name) noSuch("protocol", name.UTF8String, __builtin_return_address(0), NULL, NULL); return p; }

// A file that an app brings along, asked for by its name (NSBundle) and not found. "It is in": the app has one that differs only in capitals, or only lacks the module in front (Swift calls a class App.Sidebar, its
// window's file is Sidebar.nib). OpenEmu, 26 December 2026: the system put an empty view in the file's place, said nothing, and the app ended without having asked anything more.
static void resourceMissed(NSBundle *b, NSString *name, NSString *type, void *from) {
    if (!name.length || askedOff) return;
    if (!type.length) { type = name.pathExtension; name = name.stringByDeletingPathExtension; } else if ([type hasPrefix:@"."]) type = [type substringFromIndex:1];
    NSString *whole = type.length ? [NSString stringWithFormat:@"%@.%@", name, type] : name, *there = nil;
    for (NSString *p in type.length ? [b pathsForResourcesOfType:type inDirectory:nil] : @[]) { NSString *has = p.lastPathComponent.stringByDeletingPathExtension;
        if ([has caseInsensitiveCompare:name.lastPathComponent] == NSOrderedSame || [name hasSuffix:[@"." stringByAppendingString:has]]) { there = p; break; } }
    static NSSet *pictures; if (!pictures) pictures = [[NSSet alloc] initWithObjects:@"png", @"tiff", @"tif", @"jpg", @"jpeg", @"jpe", @"icns", @"gif", @"bmp", @"pdf", @"pict", @"pct", @"pic", @"'pict'", @"car", nil];
    if (!there && [pictures containsObject:type.lowercaseString]) return;  // a picture is asked for under some 25 endings, and last without any: that one is told
    noSuch("resource", whole.UTF8String, from, there.fileSystemRepresentation, NULL);
}
static id (*pathWas)(id, SEL, id, id), (*pathInWas)(id, SEL, id, id, id), (*urlWas)(id, SEL, id, id), (*urlInWas)(id, SEL, id, id, id);
static id pathNow(id me, SEL s, id name, id type) { id r = pathWas(me, s, name, type); if (!r) resourceMissed(me, name, type, __builtin_return_address(0)); return r; }
static id pathInNow(id me, SEL s, id name, id type, id at) { id r = pathInWas(me, s, name, type, at); if (!r && !at) resourceMissed(me, name, type, __builtin_return_address(0)); return r; }
static id urlNow(id me, SEL s, id name, id type) { id r = urlWas(me, s, name, type); if (!r) resourceMissed(me, name, type, __builtin_return_address(0)); return r; }
static id urlInNow(id me, SEL s, id name, id type, id at) { id r = urlInWas(me, s, name, type, at); if (!r && !at) resourceMissed(me, name, type, __builtin_return_address(0)); return r; }
static void watchResources(void) {
    struct { SEL s; IMP now; void *was; } all[] = {{@selector(pathForResource:ofType:), (IMP)pathNow, &pathWas}, {@selector(pathForResource:ofType:inDirectory:), (IMP)pathInNow, &pathInWas},
        {@selector(URLForResource:withExtension:), (IMP)urlNow, &urlWas}, {@selector(URLForResource:withExtension:subdirectory:), (IMP)urlInNow, &urlInWas}};
    for (int i = 0; i < 4; i++) { Method m = class_getInstanceMethod(objc_getClass("NSBundle"), all[i].s); if (m) *(IMP *)all[i].was = method_setImplementation(m, all[i].now); }
}

static kern_return_t serviceAsked(mach_port_t port, const char *name, mach_port_t *out) {
    kern_return_t r = bootstrap_look_up(port, name, out);
    if (r) noSuch("service", name, __builtin_return_address(0), NULL, NULL);
    return r;
}

static void deviceName(CFDictionaryRef matching, char *out, size_t size) {
    *out = 0; if (!matching) return;
    static NSString *const keys[] = {@"IOProviderClass", @"IONameMatch", @"IOPropertyMatch", @"IOParentMatch"};
    for (int i = 0; i < 4; i++) { id v = [(NSDictionary *)matching objectForKey:keys[i]]; if (v) { strlcat(out, *out ? " " : "", size); strlcat(out, [[[v description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "] UTF8String], size); } }
}

static io_service_t deviceAsked(mach_port_t port, CFDictionaryRef matching) {  // it takes the dictionary away, so its name is read before
    char name[260]; deviceName(matching, name, sizeof name); io_service_t found = IOServiceGetMatchingService(port, matching);
    if (!found) noSuch("device", name, __builtin_return_address(0), NULL, NULL);
    return found;
}

static kern_return_t devicesAsked(mach_port_t port, CFDictionaryRef matching, io_iterator_t *out) {
    char name[260]; deviceName(matching, name, sizeof name); kern_return_t r = IOServiceGetMatchingServices(port, matching, out); BOOL none = r || !out || !*out;
    if (!none) { io_object_t one = IOIteratorNext(*out); none = !one; if (one) IOObjectRelease(one); IOIteratorReset(*out); }
    if (none) noSuch("device", name, __builtin_return_address(0), NULL, NULL);
    return r;
}

// The generated half of Darling's Swift frameworks (factory/swift/Kept.swift) looks for this name and calls it when an app reaches a function that only has a neutral answer.
__attribute__((visibility("default"))) void darling_unfinished_called(const char *what) {
    if (askedOff || !what || !askedNew("unfinished", what)) return;
    void *stack[40]; int n = backtrace(stack, 40); const char *ours = NULL; Dl_info in;
    for (int i = 0; i < n && !ours; i++) if (dladdr(stack[i], &in) && in.dli_fname && strstr(in.dli_fname, ".app/")) ours = in.dli_fname;
    char text[600]; int size = snprintf(text, sizeof text, "WITNESS unfinished %s%s%s\n", what, ours ? " | called by " : " | not by the app itself", ours ? lastPart(ours) : "");
    if (size > 0) write(2, text, size < (int)sizeof text ? size : (int)sizeof text - 1);
}

static int valueAsked(const char *name, void *old, size_t *size, void *new, size_t more) {
    int r = sysctlbyname(name, old, size, new, more);
    if (r && errno == ENOENT) noSuch("value", name, __builtin_return_address(0), NULL, NULL);
    return r;
}

// ---- what the system refused lately ----
// An app that ends says "unable to open database file", or nothing at all, and not which file. Apps are refused files all the time, so nothing is said while one lives: the last refusals are
// kept, each once, and told when it crashes or ends itself with an error. "WITNESS refused 0.2 s before: open file:///Users/... : No such file or directory | asked by WHO". 26 December 2026: Clipy.
#include <dirent.h>
#include <fcntl.h>
#include <spawn.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <mach/mach_time.h>
#define REFUSALS 48
static struct { uint32_t hash; int why; uint64_t when; void *from; const char *what; char name[220]; } refusals[REFUSALS]; static uint32_t refusalCount;

#define MACH_SAYS 100000  // "why" is an answer of the Mach kernel from here on, and not an errno
// May be called with any lock held and inside malloc: it copies and calls nothing (strerror() allocates, dladdr() takes a lock). Words are made when it is told.
static void refused(const char *what, const char *name, void *from) {
    int why = errno; if (askedOff || !name || why == EINTR || why == EAGAIN || why == EINPROGRESS || why == EEXIST) return;
    uint32_t h = 2166136261u ^ (uint32_t)why; for (const char *p = what; *p; p++) h = (h ^ (uint8_t)*p) * 16777619u; for (const char *p = name; *p; p++) h = (h ^ (uint8_t)*p) * 16777619u;
    for (int i = 0; i < REFUSALS; i++) if (__atomic_load_n(&refusals[i].hash, __ATOMIC_RELAXED) == h) { refusals[i].when = mach_absolute_time(); return; }
    uint32_t i = __atomic_fetch_add(&refusalCount, 1, __ATOMIC_RELAXED) % REFUSALS; __atomic_store_n(&refusals[i].hash, 0, __ATOMIC_RELAXED);
    refusals[i].what = what; refusals[i].why = why; refusals[i].from = from; size_t n = 0; while (n < sizeof refusals[i].name - 1 && name[n]) { refusals[i].name[n] = name[n]; n++; } refusals[i].name[n] = 0;
    refusals[i].when = mach_absolute_time(); __atomic_store_n(&refusals[i].hash, h, __ATOMIC_RELAXED);
}

// The name as the folder has it, if it differs only in capitals: a Mac's disk takes both for the same file.
static const char *otherSpelling(const char *path, char *to, size_t size) {
    const char *name = strrchr(path, '/'); if (*path != '/' || !name || !name[1] || name - path >= 1000) return NULL;
    char folder[1024]; memcpy(folder, path, name - path); folder[name - path] = 0; DIR *d = opendir(*folder ? folder : "/"); if (!d) return NULL;
    const char *found = NULL; struct dirent *e; while (!found && (e = readdir(d))) if (!strcasecmp(e->d_name, name + 1) && strcmp(e->d_name, name + 1)) { strlcpy(to, e->d_name, size); found = to; }
    closedir(d); return found;
}

static void tellRefusals(int most) {  // the newest last; called from the fault handler too
    uint64_t now = mach_absolute_time(); mach_timebase_info_data_t base; mach_timebase_info(&base); int order[REFUSALS], n = 0;
    for (int i = 0; i < REFUSALS; i++) if (refusals[i].hash) { int k = n++; while (k && refusals[order[k - 1]].when > refusals[i].when) { order[k] = order[k - 1]; k--; } order[k] = i; }
    for (int k = n > most ? n - most : 0; k < n; k++) {
        char text[760]; Dl_info in; int i = order[k], why = refusals[i].why; double before = (double)(now - refusals[i].when) * base.numer / base.denom / 1e9;
        int size = snprintf(text, sizeof text, "WITNESS refused %.1f s before: %s %s: %s | asked by %s\n", before, refusals[i].what, refusals[i].name, why >= MACH_SAYS ? mach_error_string(why - MACH_SAYS) : why > 0 && why < sys_nerr ? sys_errlist[why] : "?", dladdr(refusals[i].from, &in) ? lastPart(in.dli_fname) : "?");
        char other[300]; if (why == ENOENT && size > 1 && size < (int)sizeof text && otherSpelling(refusals[i].name, other, sizeof other)) size += snprintf(text + size - 1, sizeof text - size, " | it is in %s\n", other) - 1;
        if (size > 0) write(2, text, size < (int)sizeof text ? size : (int)sizeof text - 1);
    }
}

#define FROM __builtin_return_address(0)
static int openAsked(const char *path, int flags, int mode) { int r = open(path, flags, mode); if (r < 0) refused("open", path, FROM); return r; }
static int openatAsked(int at, const char *path, int flags, int mode) { int r = openat(at, path, flags, mode); if (r < 0) refused("open", path, FROM); return r; }
static FILE *fopenAsked(const char *path, const char *mode) { FILE *r = fopen(path, mode); if (!r) refused("open", path, FROM); return r; }
static int statAsked(const char *path, struct stat *to) { int r = stat(path, to); if (r) refused("stat", path, FROM); return r; }
static int accessAsked(const char *path, int mode) { int r = access(path, mode); if (r) refused("access", path, FROM); return r; }
static int mkdirAsked(const char *path, mode_t mode) { int r = mkdir(path, mode); if (r) refused("mkdir", path, FROM); return r; }
static int renameAsked(const char *path, const char *to) { int r = rename(path, to); if (r) refused("rename", path, FROM); return r; }
static int spawnAsked(pid_t *pid, const char *path, const posix_spawn_file_actions_t *a, const posix_spawnattr_t *b, char *const v[], char *const e[]) { int r = posix_spawn(pid, path, a, b, v, e); if (r) { int kept = errno; errno = r; refused("start", path, FROM); errno = kept; } return r; }
static int connectAsked(int s, const struct sockaddr *to, socklen_t size) { int r = connect(s, to, size); if (r && to && to->sa_family == AF_UNIX) refused("connect", ((const struct sockaddr_un *)to)->sun_path, FROM); return r; }

// Memory: programs that make machine code themselves (Java, .NET, browsers) end at once when they don't get it, and say no more than "out of memory". 26 December 2026: RoslynPad.
#include <mach/mach_error.h>
#include <mach/mach_vm.h>
#include <sys/mman.h>
static void refusedMemory(const char *what, kern_return_t kr, mach_vm_address_t at, mach_vm_size_t size, int flags, void *from) {
    if (askedOff || kr == KERN_SUCCESS) return;
    char text[220]; int kept = errno, used = snprintf(text, sizeof text, "%#llx bytes, flags %#x, at %#llx", size, flags, at); mach_vm_address_t next = at;
    for (int k = 0; at && k < 4 && used < (int)sizeof text && next < at + size; k++) {  // what is there now: address, size, what may be done with it, shared or not
        mach_vm_address_t start = next; mach_vm_size_t is = 0; struct vm_region_basic_info_64 info; mach_msg_type_number_t n = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t none = MACH_PORT_NULL;
        if (mach_vm_region(mach_task_self(), &start, &is, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &n, &none) != KERN_SUCCESS || start >= at + size) { used += snprintf(text + used, sizeof text - used, "; nothing at %#llx", next); break; }
        if (start > next) used += snprintf(text + used, sizeof text - used, "; nothing at %#llx", next);
        if (used < (int)sizeof text) used += snprintf(text + used, sizeof text - used, "; %#llx+%#llx %d/%d%s", start, is, info.protection, info.max_protection, info.shared ? " shared" : "");
        next = start + is;
    }
    errno = MACH_SAYS + kr; refused(what, text, from); errno = kept;
}
static kern_return_t remapAsked(vm_map_t to, vm_address_t *at, vm_size_t size, vm_address_t mask, int flags, vm_map_t from, vm_address_t source, boolean_t copy, vm_prot_t *now, vm_prot_t *most, vm_inherit_t inherit) { kern_return_t kr = vm_remap(to, at, size, mask, flags, from, source, copy, now, most, inherit); if (kr) refusedMemory("vm_remap", kr, source, size, flags, FROM); return kr; }
static kern_return_t bigRemapAsked(vm_map_t to, mach_vm_address_t *at, mach_vm_size_t size, mach_vm_offset_t mask, int flags, vm_map_t from, mach_vm_address_t source, boolean_t copy, vm_prot_t *now, vm_prot_t *most, vm_inherit_t inherit) { kern_return_t kr = mach_vm_remap(to, at, size, mask, flags, from, source, copy, now, most, inherit); if (kr) refusedMemory("mach_vm_remap", kr, source, size, flags, FROM); return kr; }
static kern_return_t allocateAsked(vm_map_t to, vm_address_t *at, vm_size_t size, int flags) { kern_return_t kr = vm_allocate(to, at, size, flags); if (kr) refusedMemory("vm_allocate", kr, flags & VM_FLAGS_ANYWHERE ? 0 : *at, size, flags, FROM); return kr; }
static kern_return_t bigAllocateAsked(vm_map_t to, mach_vm_address_t *at, mach_vm_size_t size, int flags) { kern_return_t kr = mach_vm_allocate(to, at, size, flags); if (kr) refusedMemory("mach_vm_allocate", kr, flags & VM_FLAGS_ANYWHERE ? 0 : *at, size, flags, FROM); return kr; }
static kern_return_t protectAsked(vm_map_t in, vm_address_t at, vm_size_t size, boolean_t most, vm_prot_t to) { kern_return_t kr = vm_protect(in, at, size, most, to); if (kr) refusedMemory("vm_protect", kr, at, size, to, FROM); return kr; }
static kern_return_t bigProtectAsked(vm_map_t in, mach_vm_address_t at, mach_vm_size_t size, boolean_t most, vm_prot_t to) { kern_return_t kr = mach_vm_protect(in, at, size, most, to); if (kr) refusedMemory("mach_vm_protect", kr, at, size, to, FROM); return kr; }
static kern_return_t mapAsked(vm_map_t to, mach_vm_address_t *at, mach_vm_size_t size, mach_vm_offset_t mask, int flags, mem_entry_name_port_t object, memory_object_offset_t offset, boolean_t copy, vm_prot_t now, vm_prot_t most, vm_inherit_t inherit) { kern_return_t kr = mach_vm_map(to, at, size, mask, flags, object, offset, copy, now, most, inherit); if (kr) refusedMemory("mach_vm_map", kr, flags & VM_FLAGS_ANYWHERE ? 0 : *at, size, flags, FROM); return kr; }
static void *mmapAsked(void *at, size_t size, int access, int flags, int fd, off_t offset) {
    void *r = mmap(at, size, access, flags, fd, offset);
    if (r == MAP_FAILED && !askedOff) { char text[160]; int why = errno; snprintf(text, sizeof text, "%#zx bytes at %p, access %d, flags %#x, %s", size, at, access, flags, fd < 0 ? "no file" : "a file"); errno = why; refused("mmap", text, FROM); errno = why; }
    return r;
}
static int mprotectAsked(void *at, size_t size, int access) { int r = mprotect(at, size, access); if (r && !askedOff) { char text[120]; int why = errno; snprintf(text, sizeof text, "%#zx bytes at %p, access %d", size, at, access); errno = why; refused("mprotect", text, FROM); errno = why; } return r; }

static void exitAsked(int code) { if (code) { char text[80]; int n = snprintf(text, sizeof text, "WITNESS ends itself with code %d\n", code); write(2, text, n); tellRefusals(12); } exit(code); }

__attribute__((used, section("__DATA,__interpose"))) static struct { const void *mine, *theirs; } askedByName[] = {
    {(const void *)symbolAsked, (const void *)dlsym}, {(const void *)libraryAsked, (const void *)dlopen}, {(const void *)classFromText, (const void *)NSClassFromString},
    {(const void *)classGot, (const void *)objc_getClass}, {(const void *)classLooked, (const void *)objc_lookUpClass}, {(const void *)protocolFromText, (const void *)NSProtocolFromString},
    {(const void *)serviceAsked, (const void *)bootstrap_look_up}, {(const void *)deviceAsked, (const void *)IOServiceGetMatchingService}, {(const void *)devicesAsked, (const void *)IOServiceGetMatchingServices},
    {(const void *)valueAsked, (const void *)sysctlbyname}, {(const void *)openAsked, (const void *)open}, {(const void *)openatAsked, (const void *)openat}, {(const void *)fopenAsked, (const void *)fopen},
    {(const void *)statAsked, (const void *)stat}, {(const void *)accessAsked, (const void *)access}, {(const void *)mkdirAsked, (const void *)mkdir}, {(const void *)renameAsked, (const void *)rename},
    {(const void *)spawnAsked, (const void *)posix_spawn}, {(const void *)connectAsked, (const void *)connect}, {(const void *)exitAsked, (const void *)exit},
    {(const void *)remapAsked, (const void *)vm_remap}, {(const void *)bigRemapAsked, (const void *)mach_vm_remap}, {(const void *)allocateAsked, (const void *)vm_allocate}, {(const void *)bigAllocateAsked, (const void *)mach_vm_allocate},
    {(const void *)protectAsked, (const void *)vm_protect}, {(const void *)bigProtectAsked, (const void *)mach_vm_protect}, {(const void *)mapAsked, (const void *)mach_vm_map}, {(const void *)mmapAsked, (const void *)mmap}, {(const void *)mprotectAsked, (const void *)mprotect}};

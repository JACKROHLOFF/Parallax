// A name that a library exports is found by dlsym(), in every library of the system. Learnt from the applications made with Flutter: the loader looked a name up by halving a list that nobody had sorted.
// Each library: up to 400 of its names, evenly taken.
#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
int main(void) { @autoreleasepool {
    for (NSString *at in @[@"/System/Library/Frameworks", @"/usr/lib"]) for (NSString *f in [[NSFileManager defaultManager] contentsOfDirectoryAtPath:at error:NULL]) {
        NSString *p = [f hasSuffix:@".framework"] ? [NSString stringWithFormat:@"%@/%@/%@", at, f, [f stringByDeletingPathExtension]] : [f hasSuffix:@".dylib"] ? [at stringByAppendingPathComponent:f] : nil; if (p) dlopen(p.fileSystemRepresentation, RTLD_LAZY | RTLD_LOCAL); }
    int asked = 0;
    for (uint32_t i = 0; i < _dyld_image_count(); i++) {
        const struct mach_header_64 *h = (void *)_dyld_get_image_header(i); const char *path = _dyld_get_image_name(i); if (h->magic != MH_MAGIC_64 || h->filetype != MH_DYLIB) continue; intptr_t slide = _dyld_get_image_vmaddr_slide(i);
        const struct symtab_command *s = NULL; const struct segment_command_64 *link = NULL; const struct load_command *c = (void *)(h + 1);
        for (uint32_t k = 0; k < h->ncmds; k++, c = (void *)((char *)c + c->cmdsize)) { if (c->cmd == LC_SYMTAB) s = (void *)c; else if (c->cmd == LC_SEGMENT_64 && !strcmp(((struct segment_command_64 *)c)->segname, SEG_LINKEDIT)) link = (void *)c; }
        if (!s || !link) continue; const char *base = (char *)slide + link->vmaddr - link->fileoff; const struct nlist_64 *n = (void *)(base + s->symoff); const char *words = base + s->stroff; void *lib = dlopen(path, RTLD_LAZY | RTLD_NOLOAD); if (!lib) { printf("not open\t%s\n", path); continue; }
        uint32_t step = MAX(1u, s->nsyms / 400), lost = 0, had = 0; const char *one = "";
        for (uint32_t k = 0; k < s->nsyms; k += step) { if ((n[k].n_type & (N_STAB | N_PEXT)) || !(n[k].n_type & N_EXT) || (n[k].n_type & N_TYPE) != N_SECT) continue; const char *w = words + n[k].n_un.n_strx; if (*w++ != '_') continue; had++; asked++; if (!dlsym(lib, w)) { lost++; one = w; } }
        if (lost) printf("name\t%s\t%u of %u, such as %s\n", path, lost, had, one);
    }
    printf("finished\t%d\n", asked); fflush(stdout); _exit(0);
} }

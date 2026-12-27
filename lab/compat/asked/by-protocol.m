// Every method that a public class has because it adopts a protocol: does it answer to it? Without a file: prints "class method" for each on this system.
// With DARLING_LIST=FILE (what macOS printed): prints the ones that are missing here.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <dlfcn.h>
static void of(Protocol *p, Class c, BOOL meta, NSMutableSet *out) {
    for (int required = 0; required < 2; required++) {
        unsigned n = 0;
        struct objc_method_description *m = protocol_copyMethodDescriptionList(p, required, !meta, &n);
        for (unsigned i = 0; i < n; i++)
            if (class_getInstanceMethod(meta ? object_getClass(c) : c, m[i].name) && sel_getName(m[i].name)[0] != '_')
                [out addObject:[NSString stringWithFormat:@"%s %c%s %s", class_getName(c), meta ? '+' : '-', sel_getName(m[i].name), protocol_getName(p)]];
        free(m);
    }
    unsigned n = 0;
    Protocol **more = protocol_copyProtocolList(p, &n);
    for (unsigned i = 0; i < n; i++) of(more[i], c, meta, out);
    free(more);
}
int main(int argc, char **argv) {
    @autoreleasepool {
        for (NSString *name in [[NSFileManager defaultManager] contentsOfDirectoryAtPath:@"/System/Library/Frameworks" error:NULL])
            if (![@"Python.framework Ruby.framework Tk.framework Tcl.framework MetalPerformanceShaders.framework" containsString:name]) dlopen([[NSString stringWithFormat:@"/System/Library/Frameworks/%@/%@", name, [name stringByDeletingPathExtension]] fileSystemRepresentation], RTLD_LAZY);
        const char *list = getenv("DARLING_LIST");
        if (list) {
            int all = 0, gone = 0, classes = 0;
            NSMutableSet *without = [NSMutableSet set];
            for (NSString *line in [[NSString stringWithContentsOfFile:@(list) encoding:NSUTF8StringEncoding error:NULL] componentsSeparatedByString:@"\n"]) {
                NSArray *w = [line componentsSeparatedByString:@" "];
                if ([w count] != 3) continue;
                Class c = objc_getClass([w[0] UTF8String]);
                if (!c) { [without addObject:w[0]]; continue; }
                all++;
                SEL s = sel_registerName([[w[1] substringFromIndex:1] UTF8String]);
                if (!class_getInstanceMethod([w[1] hasPrefix:@"+"] ? object_getClass(c) : c, s)) { gone++; printf("%s\n", [line UTF8String]); }
            }
            printf("# %d of %d are missing; %d classes are not here\n", gone, all, (int)[without count]);
            return 0;
        }
        int n = objc_getClassList(NULL, 0);
        Class *all = malloc(sizeof(Class) * n);
        n = objc_getClassList(all, n);
        for (int i = 0; i < n; i++) {
            const char *name = class_getName(all[i]), *image = class_getImageName(all[i]);
            if (name[0] == '_' || strchr(name, '.') || !image || !strstr(image, "/Frameworks/") || strstr(image, "PrivateFrameworks")) continue;
            NSMutableSet *out = [NSMutableSet set];
            unsigned k = 0;
            Protocol **p = class_copyProtocolList(all[i], &k);
            for (unsigned j = 0; j < k; j++) { of(p[j], all[i], NO, out); of(p[j], all[i], YES, out); }
            free(p);
            for (NSString *s in [[out allObjects] sortedArrayUsingSelector:@selector(compare:)]) printf("%s\n", [s UTF8String]);
        }
    }
    return 0;
}

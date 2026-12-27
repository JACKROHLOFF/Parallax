// have.m LIST: for each line "class<TAB>sign<TAB>selector": does this Darling answer it? Prints the lines that it doesn't, and "-<TAB>class" for a class that isn't there.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
int main(int argc, char **argv) {
  @autoreleasepool {
    [NSApplication sharedApplication]; FILE *f = fopen(argv[1], "r"); char *l = NULL; size_t z = 0; if (!f) return 2;
    while (getline(&l, &z, f) > 0) {
      l[strcspn(l, "\n")] = 0; char *s = strchr(l, '\t'); if (!s) continue; *s++ = 0; char *m = strchr(s, '\t'); *m++ = 0; Class c = objc_getClass(l);
      if (!c) { printf("-\t%s\n", l); continue; }
      if (!class_respondsToSelector(*s == '+' ? object_getClass(c) : c, sel_registerName(m))) printf("%s\t%s\t%s\n", l, s, m);
    }
  }
  return 0;
}

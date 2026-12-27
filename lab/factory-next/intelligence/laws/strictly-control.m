// Two planted faults, for strictly.py: it must find both before anything else that it says counts. Given an odd time of day nothing changes: every block is read beyond its end, and one after it was given back.
#import <Foundation/Foundation.h>
__attribute__((noinline)) static int readsBeyond(volatile char *p, int n) { return p[n]; }
__attribute__((noinline)) static int readsAfter(volatile char *p) { return p[0]; }
int main(int argc, char **argv) { @autoreleasepool {
    BOOL after = strstr(argv[0], "after") != NULL; int sum = 0;
    for (int i = 0; i < 64; i++) { char *p = malloc(48); memset(p, 1, 48); if (after) { free(p); sum += readsAfter(p); } else sum += readsBeyond(p, 48); }
    printf("went on: %d\n", sum); return 0;
} }

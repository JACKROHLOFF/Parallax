// watch_test.m: does "watch" of mac-suite/suite/swap.m count right and change nothing? A program in Darling: LAB/probes/swap.dylib is loaded once the classes are there.
//   cloud/guest.sh LAB/scratch/watch /probes/watch_test [log]     with "log": the same for the calls that are written down
#import <Foundation/Foundation.h>
#include <dlfcn.h>
#include <unistd.h>
typedef struct { double a, b, c, d; } Four;
@interface Top : NSObject @end
@implementation Top - (int) inherited: (int) x { return x + 1; } @end
@interface Low : Top @end
@implementation Low
- (Four) four: (double) x with: (int) a and: (int) b and: (int) c and: (int) d and: (int) e { return (Four){x, a + b, c + d, e}; }
- (NSString *) words: (NSString *) f, ... { va_list l; va_start(l, f); NSString *s = [[[NSString alloc] initWithFormat: f arguments: l] autorelease]; va_end(l); return s; }
- (void) raise { [NSException raise: @"Mine" format: @"%d", 7]; }
+ (long double) wide: (long double) x { return x * 2; }
- (int) never { return 0; }
@end
int main(int argc, char **argv) {
    @autoreleasepool {
        const char *what = argc > 1 ? argv[1] : "watch";
        FILE *f = fopen("/tmp/watched", "w");
        const char *methods[] = {"-[Low four:with:and:and:and:and:]", "-[Low words:]", "-[Low raise]", "+[Low wide:]", "-[Low inherited:]", "-[Low never]", "-[Low missing]"}; for (int i = 0; i < 7; i++) fprintf(f, "%s\t%s\n", what, methods[i]); fclose(f);
        setenv("SWAP", "/tmp/watched", 1);
        void *h = dlopen("/Volumes/SystemRoot/probes/swap.dylib", RTLD_NOW | RTLD_GLOBAL);
        void (*part)(const char *) = dlsym(RTLD_DEFAULT, "seam_part");
        if (!h || !part) { printf("FAIL not loaded: %s\n", dlerror()); return 1; }
        Low *l = [Low new]; int bad = 0;
        part("menu one\nof two");
        for (int i = 0; i < 1000; i++) { Four r = [l four: 1.5 with: 1 and: 2 and: 3 and: 4 and: 5]; bad += !(r.a == 1.5 && r.b == 3 && r.c == 7 && r.d == 5); }
        bad += ![[l words: @"%d %.1f %@", 4, 2.5, @"x"] isEqual: @"4 2.5 x"];
        part("menu two");
        @try { [l raise]; bad++; } @catch (NSException *e) { bad += ![[e reason] isEqual: @"7"]; }
        bad += [Low wide: 1.25L] != 2.5L; bad += [l inherited: 1] != 2;
        dispatch_apply(4000, dispatch_get_global_queue(0, 0), ^(size_t i) { [l inherited: 1]; });
        part("end"); usleep(700000);
        printf(bad ? "FAIL %d answers changed\n" : "PASS nothing changed\n", bad); fflush(stdout);
        return bad != 0;
    }
}

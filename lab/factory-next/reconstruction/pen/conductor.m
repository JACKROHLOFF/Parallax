// conductor.m: rides along with witness.m where the clock jumps (clock.c). The farm's driver asks from outside and waits; here nobody outside is waited for: once the app's windows have settled, this asks the explorer from inside, and ends the process when it is done.
#import <AppKit/AppKit.h>
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>
static char at[1024];
static NSString *look(void) {
    __block NSString *s = nil; dispatch_semaphore_t done = dispatch_semaphore_create(0);
    CFRunLoopPerformBlock(CFRunLoopGetMain(), kCFRunLoopCommonModes, ^{ @autoreleasepool { NSMutableString *t = [NSMutableString new]; if (NSApp) for (NSWindow *w in [NSApp windows]) if ([w isVisible]) [t appendFormat:@"%@ %@|", NSStringFromClass([w class]), NSStringFromRect([w frame])]; s = t; } dispatch_semaphore_signal(done); }); CFRunLoopWakeUp(CFRunLoopGetMain());
    return dispatch_semaphore_wait(done, dispatch_time(0, 4e9)) ? nil : s;
}
static void ask(int n, const char *what) { char p[1100], q[1100]; snprintf(p, sizeof p, "%s/%d.half", at, n); snprintf(q, sizeof q, "%s/%d.ask", at, n); FILE *f = fopen(p, "w"); if (!f) return; fputs(what, f); fclose(f); rename(p, q); }
static BOOL there(int n) { char p[1100]; snprintf(p, sizeof p, "%s/%d.json", at, n); return access(p, R_OK) == 0; }
static BOOL ended(void) { char p[1100], b[401] = {0}; snprintf(p, sizeof p, "%s/explored.jsonl", at); FILE *f = fopen(p, "r"); if (!f) return NO; fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, n > 400 ? n - 400 : 0, SEEK_SET); fread(b, 1, 400, f); fclose(f); return strstr(b, "{\"end\":") != NULL; }
static void *conduct(void *nothing) {
    const char *most = getenv("CONDUCT_WAIT"); double left = most ? atof(most) : 15; NSString *last = nil; int same = 0;
    for (; left > 0; left -= 0.25) { usleep(250000); NSString *s = look(); if (s.length && [s isEqual:last]) { if (++same >= 6) break; } else same = 0; last = s; }  // the same windows for a second and a half
    ask(1, "tree"); for (int i = 0; i < 160 && !there(1); i++) usleep(50000);
    if (!getenv("CONDUCT_LOOK")) { ask(2, "explore explore.json"); for (int i = 0; i < 40000 && !ended(); i++) usleep(50000); usleep(300000); }
    fprintf(stderr, "CONDUCTOR done\n"); void (*told)(void) = dlsym(RTLD_DEFAULT, "bare_told"); if (told) told(); _exit(0);
}
__attribute__((constructor)) static void begin(void) { const char *w = getenv("CONDUCT"); if (!w) return; strlcpy(at, w, sizeof at); pthread_t t; pthread_create(&t, NULL, conduct, NULL); }

// Every class of the system's public frameworks: an object that was made but never initialised must be given back without harm (an initialiser
// that refuses its arguments does that: [self release]; return nil;). Starts itself again after every crash.
#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <signal.h>
#include <unistd.h>
#include <dlfcn.h>
extern char **environ; static char **args; static volatile int at; static const char *who = ""; static const char *how = "";
static void next(void) { char n[16]; snprintf(n, 16, "%d", at + 1); sigset_t s; sigfillset(&s); sigprocmask(SIG_UNBLOCK, &s, NULL); char *v[] = {args[0], n, args[1] ? args[2] : NULL, NULL}; execve(args[0], v, environ); _exit(9); }
static void died(int s) { char b[300]; int n = snprintf(b, 300, "%s\t%s\tsignal %d\t%d\n", how, who, s, at); write(1, b, n); next(); }
static int byName(const void *a, const void *b) { return strcmp(class_getName(*(Class *)a), class_getName(*(Class *)b)); }
static bool over; static void left(void) { if (over) return; char b[300]; int n = snprintf(b, 300, "%s\t%s\tends the program\t%d\n", how, who, at); write(1, b, n); next(); }  // exit() without a word
int main(int argc, char **argv) {
    atexit(left);
    args = argv; at = argc > 1 ? atoi(argv[1]) : 0; const char *part = argc > 2 ? argv[2] : "0/1"; int mine = atoi(part), of = strchr(part, '/') ? atoi(strchr(part, '/') + 1) : 1; // 0 1/3: every third class, the second third
    static char spare[65536]; stack_t other = {.ss_sp = spare, .ss_size = sizeof spare}; sigaltstack(&other, NULL);
    struct sigaction a = {.sa_handler = died, .sa_flags = SA_ONSTACK | SA_NODEFER}; for (const int *s = (int[]){SIGSEGV, SIGBUS, SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGALRM, 0}; *s; s++) sigaction(*s, &a, NULL);
    @autoreleasepool { [NSApplication sharedApplication]; }
    for (const char **f = (const char *[]){"CoreData", "QuartzCore", "CoreImage", "SceneKit", "SpriteKit", "PDFKit", "WebKit", "AVFoundation", "MapKit", "UserNotifications", "GameController", "CoreBluetooth", "Metal", "MetalKit", "QuickLookUI", "AVKit", "JavaScriptCore", "Contacts", "EventKit", "StoreKit", "CoreLocation", NULL}; *f; f++) { char p[200]; snprintf(p, 200, "/System/Library/Frameworks/%s.framework/%s", *f, *f); dlopen(p, RTLD_LAZY); }
    unsigned n = 0; Class *all = objc_copyClassList(&n); qsort(all, n, sizeof *all, byName); int asked = 0;
    for (; at < (int)n; at++) @autoreleasepool {
        if (at % of != mine) continue;
        Class c = all[at]; who = class_getName(c); const char *image = class_getImageName(c);
        if (!image || !strstr(image, "/System/Library/Frameworks/") || who[0] == '_' || strchr(who, '.') || !strncmp(who, "OS_", 3) || !strncmp(who, "DOM", 3) || !strncmp(who, "CGS", 3)) continue; // (DOM: WebKit's own old objects)
        Class root = c; while (class_getSuperclass(root)) root = class_getSuperclass(root); if (strcmp(class_getName(root), "NSObject")) continue;
        asked++; alarm(5); how = "alloc";
        @try { id o = [c alloc]; how = "release"; [o release]; } @catch (NSException *e) { printf("raises in %s\t%s\t%.120s\n", how, who, e.reason.UTF8String); fflush(stdout); }
        alarm(0);
    }
    over = true; printf("finished\t%d of %u\n", asked, n); fflush(stdout); _exit(0);
}

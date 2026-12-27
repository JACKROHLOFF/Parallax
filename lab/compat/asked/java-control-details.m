// Java's controls (JavaRuntimeSupport): for every widget in its regular size, what part of the given rectangle it draws in, whether a state, a size or a value changes the picture, and which calls end the program.
// Each widget is asked in a program of its own that is an app (NSApplication exists) but has no window. Only measures are printed, no pictures. Also the parts of a scroll bar, what a point hits, and calls with NULL.
// Build: xcrun clang -w -framework JavaRuntimeSupport -framework Cocoa java-control-details.m
#import <Cocoa/Cocoa.h>
#import <JavaRuntimeSupport/JavaRuntimeSupport.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>
enum { W = 240, H = 120 };
static uint32_t pixels[W * H]; static CGContextRef context; static JRSUIRendererRef renderer;
static void number(JRSUIControlRef c, int key, double value) { CFNumberRef n = CFNumberCreate(NULL, kCFNumberDoubleType, &value); JRSUIControlSetValueByKey(c, JRSUIGetKey(key), n); CFRelease(n); }
static uint64_t draw(JRSUIControlRef c, CGRect r, char *where) {
    memset(pixels, 0, sizeof pixels); JRSUIControlDraw(renderer, c, context, r);
    uint64_t sum = 0; int x0 = W, y0 = H, x1 = -1, y1 = -1, n = 0;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { uint32_t p = pixels[(H - 1 - y) * W + x]; sum = sum * 1099511628211u + p; if (p >> 24 > 12) { n++; x0 = MIN(x0, x); x1 = MAX(x1, x); y0 = MIN(y0, y); y1 = MAX(y1, y); } }
    if (where) { if (n) sprintf(where, "draws in %g %g %d %d (%d pixels)", x0 - r.origin.x, y0 - r.origin.y, x1 - x0 + 1, y1 - y0 + 1, n); else strcpy(where, "draws nothing"); }
    return sum;
}
static JRSUIControlRef make(int widget) {
    JRSUIControlRef c = JRSUIControlCreate(false);
    JRSUIControlSetWidget(c, widget); JRSUIControlSetState(c, kJRSUI_State_active); JRSUIControlSetSize(c, kJRSUI_Size_regular); JRSUIControlSetOrientation(c, kJRSUI_Orientation_horizontal); JRSUIControlSetDirection(c, kJRSUI_Direction_right);
    JRSUIControlSetAlignmentVertical(c, kJRSUI_AlignmentVertical_center); JRSUIControlSetAlignmentHorizontal(c, kJRSUI_AlignmentHorizontal_center); JRSUIControlSetSegmentPosition(c, kJRSUI_SegmentPosition_only);
    return c;
}
static int ask(const char *what) {
    if (strcmp(what, "no-app")) [NSApplication sharedApplication]; // without an app nothing is drawn
    CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB(); context = CGBitmapContextCreate(pixels, W, H, 8, 4 * W, space, kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Host); renderer = JRSUIRendererCreate();
    int widget = atoi(what); char where[128];
    if (widget) {
        CGRect wide = CGRectMake(40, 40, 160, 40), square = CGRectMake(100, 40, 40, 40);
        JRSUIControlRef c = make(widget); uint64_t first = draw(c, wide, where); printf("widget %d | in 160 x 40 %s", widget, where);
        uint64_t alone = draw(c, square, where); printf(" | in 40 x 40 %s", where);
        if (draw(c, wide, NULL) != first) printf(" | not the same twice");
        const char *states[] = {"", "active", "inactive", "disabled", "pressed", "pulsed", "rollover", "drag"}; printf(" | other states change it:");
        for (int i = 2; i < 8; i++) { JRSUIControlSetState(c, i); printf(" %s %d", states[i], draw(c, wide, NULL) != first); } JRSUIControlSetState(c, kJRSUI_State_active);
        const char *sizes[] = {"", "mini", "small", "regular", "large"};
        for (int i = 1; i < 5; i++) if (i != 3) { JRSUIControlSetSize(c, i); draw(c, wide, where); printf(" | %s %s", sizes[i], where); } JRSUIControlSetSize(c, kJRSUI_Size_regular);
        printf(" | value:"); double values[] = {0, 0.5, 1, 2}; for (int i = 0; i < 4; i++) { number(c, kJRSUI_Key_value, values[i]); printf(" %g %s", values[i], draw(c, wide, NULL) != first ? "changes it" : "same"); }
        CFRelease(c); c = make(widget); JRSUIControlSetValueByKey(c, JRSUIGetKey(kJRSUI_Key_focused), kCFBooleanTrue); draw(c, wide, where); printf(" | focused %s", where);
        CFRelease(c); c = make(widget); JRSUIControlSetOrientation(c, kJRSUI_Orientation_vertical); draw(c, CGRectMake(100, 20, 40, 80), where); printf(" | upright in 40 x 80 %s\n", where);
    } else if (!strcmp(what, "bar")) {
        printf("scroll to click %d\n", JRSUIControlShouldScrollToClick());
        for (int size = 1; size <= 3; size++) for (int flipped = 0; flipped < 2; flipped++) for (int upright = 0; upright < 2; upright++) {
            JRSUIControlRef c = JRSUIControlCreate(flipped); JRSUIControlSetWidget(c, kJRSUI_Widget_scrollBar); JRSUIControlSetState(c, kJRSUI_State_active); JRSUIControlSetSize(c, size); JRSUIControlSetOrientation(c, upright ? kJRSUI_Orientation_vertical : kJRSUI_Orientation_horizontal);
            CGRect track = upright ? CGRectMake(0, 0, 15, 200) : CGRectMake(0, 0, 200, 15);
            for (int k = 0; k < 6; k++) {
                double shown[] = {0.25, 0.25, 0.25, 0.01, 0.9, 1}, start[] = {0, 0.5, 1, 0, 0.5, 0}; number(c, kJRSUI_Key_thumbProportion, shown[k]); number(c, kJRSUI_Key_thumbStart, start[k]);
                printf("bar size %d flipped %d upright %d, shows %g from %g:", size, flipped, upright, shown[k], start[k]); const char *parts[] = {"", "none", "thumb", "first arrow", "last arrow", "last arrow inside", "first arrow inside", "track before", "track behind"};
                for (int p = 2; p <= 8; p++) { CGRect r = JRSUIControlGetScrollBarPartBounds(c, track, p); printf(" %s %g %g %g %g;", parts[p], r.origin.x, r.origin.y, r.size.width, r.size.height); }
                printf(" hits along the middle:"); int last = -1; for (int at = 0; at < 200; at++) { int hit = JRSUIControlGetHitPart(renderer, c, track, upright ? CGPointMake(7.5, at + 0.5) : CGPointMake(at + 0.5, 7.5)); if (hit != last) printf(" %d from %d", hit, at); last = hit; }
                printf("; beside it %d; offset for 10, 50, 200: %g, for 100: %g\n", JRSUIControlGetHitPart(renderer, c, track, CGPointMake(300, 300)), JRSUIControlGetScrollBarOffsetFor(c, track, 10, 50, 200), JRSUIControlGetScrollBarOffsetFor(c, track, 100, 50, 200));
            }
        }
    } else if (!strcmp(what, "draw-null")) { JRSUIControlDraw(renderer, NULL, context, CGRectMake(0, 0, 40, 40)); printf("drawing no control: fine\n");
    } else if (!strcmp(what, "release-null")) { JRSUIControlRelease(NULL); printf("letting go of no control: fine\n");
    } else if (!strcmp(what, "renderer-null")) { JRSUIRendererRelease(NULL); printf("letting go of no renderer: fine\n");
    } else if (!strcmp(what, "no-renderer")) { JRSUIControlDraw(NULL, make(17), context, CGRectMake(0, 0, 40, 40)); printf("drawing without a renderer: fine\n");
    } else if (!strcmp(what, "no-context")) { JRSUIControlDraw(renderer, make(17), NULL, CGRectMake(0, 0, 40, 40)); printf("drawing without a context: fine\n");
    } else if (!strncmp(what, "when", 4)) { // which settings make a widget draw at all, when the ordinary ones don't
        widget = atoi(what + 4); int asked = 0, drew = 0, shown = 0; int state[9] = {0}, size[9] = {0}, way[9] = {0}, position[9] = {0}, with[4] = {0};
        for (int st = 1; st < 8; st++) for (int sz = 1; sz < 5; sz++) for (int d = 0; d < 9; d++) for (int g = 1; g < 5; g++) for (int k = 0; k < 4; k++) {
            JRSUIControlRef c = make(widget); JRSUIControlSetState(c, st); JRSUIControlSetSize(c, sz); JRSUIControlSetDirection(c, d); JRSUIControlSetSegmentPosition(c, g); if (k & 1) number(c, kJRSUI_Key_value, 1); if (k & 2) JRSUIControlSetValueByKey(c, JRSUIGetKey(kJRSUI_Key_focused), kCFBooleanTrue);
            draw(c, CGRectMake(40, 40, 160, 40), where); asked++; if (strcmp(where, "draws nothing")) { drew++; state[st]++; size[sz]++; way[d]++; position[g]++; with[k]++; if (shown++ < 3) printf("widget %d with state %d, size %d, direction %d, position %d, value %d, focused %d %s\n", widget, st, sz, d, g, k & 1, k >> 1, where); } CFRelease(c); }
        printf("widget %d draws in %d of %d settings", widget, drew, asked); int *all[] = {state, size, way, position}; const char *names[] = {"state", "size", "direction", "position"}; if (drew) for (int i = 0; i < 4; i++) { printf(" | %s", names[i]); for (int j = 0; j < 9; j++) if (all[i][j]) printf(" %d:%d", j, all[i][j]); } printf("\n");
    } else if (!strcmp(what, "hits")) { // what moves the thumb for JRSUIControlGetHitPart
        int keys[] = {kJRSUI_Key_thumbStart, kJRSUI_Key_value, kJRSUI_Key_maximumValue}; const char *names[] = {"thumbStart", "value", "maximumValue"};
        for (int i = 0; i < 3; i++) for (double v = 0; v <= 1; v += 0.5) for (int part = 0; part < 2; part++) {
            JRSUIControlRef c = JRSUIControlCreate(true); JRSUIControlSetWidget(c, kJRSUI_Widget_scrollBar); JRSUIControlSetState(c, kJRSUI_State_active); JRSUIControlSetSize(c, kJRSUI_Size_regular); JRSUIControlSetOrientation(c, kJRSUI_Orientation_vertical); number(c, kJRSUI_Key_thumbProportion, 0.25); number(c, keys[i], v);
            if (part) JRSUIControlSetShowArrows(c, true); CGRect track = CGRectMake(0, 0, 15, 200); int last = -9; printf("shows 0.25, %s %g%s: hits", names[i], v, part ? ", with arrows" : ""); for (int at = 0; at < 200; at++) { int hit = JRSUIControlGetHitPart(renderer, c, track, CGPointMake(7.5, at + 0.5)); if (hit != last) printf(" %d from %d", hit, at); last = hit; }
            printf("; drawn picture %s\n", (draw(c, track, where), where)); }
    } else if (!strcmp(what, "no-app")) { int drew = 0; for (int i = 1; i < 72; i++) { draw(make(i), CGRectMake(40, 40, 160, 40), where); drew += strcmp(where, "draws nothing") != 0; } printf("in a program that never made an NSApplication %d of 71 widgets draw something\n", drew);
    } else if (!strcmp(what, "bare")) { char w[128]; draw(JRSUIControlCreate(false), CGRectMake(40, 40, 160, 40), w); printf("a control without any setting: %s\n", w);
    } else if (!strcmp(what, "kinds")) { printf("a control is a %s, a renderer a %s; key 20 is \"%s\"\n", CFStringGetCStringPtr(CFCopyTypeIDDescription(CFGetTypeID(make(17))), 134217984), CFStringGetCStringPtr(CFCopyTypeIDDescription(CFGetTypeID(renderer)), 134217984), [[(id)JRSUIGetKey(kJRSUI_Key_value) description] UTF8String]); }
    return 0;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        setvbuf(stdout, NULL, _IOLBF, 0);
        if (argc > 1) return ask(argv[1]);
        printf("macOS %s\n", NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
        NSMutableArray *all = [NSMutableArray arrayWithObjects: @"kinds", @"no-app", @"bare", @"draw-null", @"release-null", @"renderer-null", @"no-renderer", @"no-context", @"bar", @"hits", nil]; for (int i = 1; i <= 72; i++) [all addObject: [@(i) stringValue]]; for (NSNumber *i in @[@22, @26, @27, @38, @41, @53, @55, @64, @65, @69, @70]) [all addObject: [@"when" stringByAppendingString: i.stringValue]];
        for (NSString *one in all) { fflush(stdout); pid_t child; char *args[] = {argv[0], (char *)one.UTF8String, NULL}; extern char **environ; int how = 0; posix_spawn(&child, argv[0], NULL, NULL, args, environ); waitpid(child, &how, 0); if (WIFSIGNALED(how)) printf("%s%s: ended by signal %d\n", one.intValue ? "\nwidget " : "", one.UTF8String, WTERMSIG(how)); }
    }
    return 0;
}

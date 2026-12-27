// player.m: plays what crossed the border between a recorded app and macOS (seam.m's recording, put in order by play.py) on Darling's own frameworks, without the app. It says to each object what the app said to it, in the app's order, and when the system
// calls the app, it plays what the app did in that call and gives back what the app gave. Every answer is written down as seam.m writes it, so that play.py can lay it beside macOS's.
//   player SCRIPT      SKIP=n,n: messages that are not to be sent (an earlier play ended there)    PLAY_LIMIT=seconds
// Written, one per line: "@n" message n is sent now; "a n ANSWER"; "- n WHY" it can't be asked; "c n" the system called the app, as recorded; "l n" it didn't, and the player went on without it; "u n" the same, but the call that should have made it isn't known;
// "x CLASS SELECTOR n" the system called what macOS didn't call there (inside message n); "K ..." a class and its parents.
#import <AppKit/AppKit.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <ctype.h>
#include <pthread.h>
#include <stdatomic.h>
#include <unistd.h>
#include <fcntl.h>
#include "protocols.inc"
typedef struct { char *p, *end; } Text;
static void put(Text *t, const char *f, ...) { va_list a; va_start(a, f); int n = vsnprintf(t->p, t->end - t->p, f, a); va_end(a); if (n > 0) t->p += MIN(n, t->end - t->p - 1); }
static int borrowing;  // the app's part comes from another place of the recording: its lines are marked and never compared
static void say(const char *f, ...) { static char b[9000]; int q = 0; if (borrowing && !strchr("bT", *f)) { b[0] = 'q'; b[1] = ' '; q = 2; } va_list a; va_start(a, f); int n = q + vsnprintf(b + q, sizeof b - 1 - q, f, a); va_end(a); n = MIN(n, (int)sizeof b - 2); for (int i = 0; i < n; i++) if (b[i] == '\n') b[i] = ' '; b[n] = '\n'; write(1, b, n + 1); }
static void send(Text *t, char *begin) { *t->p = 0; say("%s", begin); }
static int hole[2];
static BOOL readable(const void *p, void *to, size_t n) { if ((uintptr_t)p < 4096) return NO; if (write(hole[1], p, n) != (ssize_t)n) return NO; return read(hole[0], to, n) == (ssize_t)n; }
static uintptr_t made[6000]; static int nmade; static int image_of(uintptr_t p) { for (int i = 0; i < nmade; i++) if (made[i] == p || p == (uintptr_t)object_getClass((id)made[i])) return 0; return -1; }  // the classes that stand for the app's own
#include "text.inc"

typedef struct Event { char kind; BOOL super, used; int n, argc, kids, room; unsigned long who; const char *cls, *self, *answer, **args; SEL sel; struct Event **kid, *up; NSInvocation *live; char *from; } Event;
static NSMutableDictionary *living;  // the recording's number of an object: the object here
static Event *now; static int skipped[400], skips, plays; static BOOL idle;
static double limit; static double clockNow(void) { return CFAbsoluteTimeGetCurrent(); }
static void play(Event *e); static void perform(Event *e); static void finish(Event *e);

#include "task.h"
static id have(unsigned long n) { if (ctx && n >= ctxRoot()) return [[ctx objectForKey:@(n)] nonretainedObjectValue]; return n ? [[living objectForKey:@(n)] nonretainedObjectValue] : nil; }
static void bind(unsigned long n, id o) { if (n && o) { [o retain]; if (task && !(ctx && n >= ctxRoot())) CFSetAddValue(numbered, o); [(ctx && n >= ctxRoot() ? ctx : living) setObject:[NSValue valueWithNonretainedObject:o] forKey:@(n)]; } }  // nothing that the recording may name again goes away

// An object that the recording never shows being made comes out of the app's nib, mostly: an empty one of its class stands in for it, so that what the app does with it can go on. What it answers says nothing about Darling: "s n" marks such messages.
static CFMutableSetRef empties; static BOOL isEmpty(id o) { return o && empties && CFSetContainsValue(empties, o); }
static id standIn(const char *cls, unsigned long n) {
    if (!n || *cls == '+') return nil; Class k = objc_getClass(cls); if (!k) return nil; BOOL may = image_of((uintptr_t)k) == 0; Class kinds[] = {[NSResponder class], [NSMenu class], [NSMenuItem class], [NSCell class], [NSController class], [NSToolbar class], [NSToolbarItem class], [NSFormatter class], [NSTableColumn class], [NSUserDefaults class], [NSUndoManager class], [NSStatusItem class], [NSWindowController class]}; for (int i = 0; i < (int)(sizeof kinds / sizeof *kinds); i++) if ([k isSubclassOfClass:kinds[i]]) may = YES; if (!may || [k isSubclassOfClass:[NSString class]] || [k isSubclassOfClass:[NSArray class]] || [k isSubclassOfClass:[NSDictionary class]] || [k isSubclassOfClass:[NSOperation class]]) return nil;
    id o = nil; @try { o = [k isSubclassOfClass:[NSApplication class]] ? [NSApplication sharedApplication] : k == [NSUserDefaults class] ? [NSUserDefaults standardUserDefaults] : k == [NSWindow class] || k == [NSPanel class] ? [[k alloc] initWithContentRect:NSMakeRect(100, 100, 480, 320) styleMask:NSTitledWindowMask | NSClosableWindowMask | NSResizableWindowMask backing:NSBackingStoreBuffered defer:YES] : [[k alloc] init]; } @catch (id x) { o = nil; }
    if (!o) return nil; if (!empties) empties = CFSetCreateMutable(NULL, 0, NULL); if (o != (id)NSApp) CFSetAddValue(empties, o); bind(n, o); return o;
}

// ---- a value from its text ----
static unsigned long whichIs(const char **s) { if (**s != 2) return 0; char *e; unsigned long n = strtoul(*s + 1, &e, 16); *s = e; return n; }
static NSString *quoted(const char **s, BOOL *whole) {
    NSMutableString *m = [NSMutableString string]; const char *p = *s + 1; unichar u;
    for (; *p && *p != '"'; p++) { if (*p == '\\' && p[1] == 'u') { char h[5] = {p[2], p[3], p[4], p[5], 0}; u = strtoul(h, 0, 16); p += 5; } else { if (*p == '\\') p++; u = (unsigned char)*p; } CFStringAppendCharacters((CFMutableStringRef)m, &u, 1); }
    if (*p) p++; if (*p == '+') { *whole = NO; strtoul(p + 1, (char **)&p, 10); } *s = p; return m;
}
static Class classNamed(const char *n) { Class c = objc_getClass(n); return c; }
static id made_(id o, BOOL all) { if (o && !all) { if (!empties) empties = CFSetCreateMutable(NULL, 0, NULL); CFSetAddValue(empties, o); } return o; }  // the recording shows only a part of its content: what it says of itself is no answer
static id object(const char **s, BOOL *whole) {
    const char *p = *s; id o = nil; unsigned long n;
    if (!strncmp(p, "nil", 3)) { *s = p + 3; return nil; }
    if (*p == '"') { BOOL all = YES; o = quoted(&p, &all); n = whichIs(&p); *s = p; if (have(n)) return have(n); if (!all) *whole = NO; if (n) made_(o, all); bind(n, o); return o; }
    if (*p == '@') { p++; char *e; if (!strncmp(p, "true", 4)) { *s = p + 4; return @YES; } if (!strncmp(p, "false", 5)) { *s = p + 5; return @NO; } double d = strtod(p, &e); BOOL frac = memchr(p, '.', e - p) || memchr(p, 'e', e - p); o = frac ? @(d) : @(strtoll(p, 0, 10)); *s = e; return o; }
    if (*p == '<') { const char *q = strpbrk(p, "\2>"); if (!q) { *whole = NO; return nil; } n = whichIs(&q); char b[300]; snprintf(b, sizeof b, "%.*s", (int)MIN(strcspn(p + 1, "\2>"), 299), p + 1); *s = *q ? q + 1 : q; o = have(n) ?: found(b, n) ?: standIn(b, n); if (!o) *whole = NO; return o; }
    if (!strncmp(p, "class ", 6)) { char b[300]; int i = 0; p += 6; while (*p && !strchr(",)\t:", *p) && i < 299) b[i++] = *p++; b[i] = 0; *s = p; o = classNamed(b); if (!o) *whole = NO; return o; }
    if (!strncmp(p, "array", 5) || !strncmp(p, "set", 3)) {
        BOOL set = *p == 's'; char *e; long count = strtol(p + (set ? 3 : 5), &e, 10); p = e; if (*p == '(') p++; NSMutableArray *m = [NSMutableArray array]; BOOL all = YES;
        while (*p && *p != ')' && *p != '.') { id x = object(&p, &all); if (x) [m addObject:x]; else all = NO; if (*p == ',') p += 2; else break; }
        while (*p && *p != ')') p++; if (*p) p++; n = whichIs(&p); *s = p; if (have(n)) return have(n); BOOL full = all && (long)[m count] == count; if (!full) *whole = NO; if (!set) made_(m, full); o = set ? (id)[NSMutableSet setWithArray:m] : m; bind(n, o); return o;
    }
    if (!strncmp(p, "dictionary", 10)) {
        char *e; long count = strtol(p + 10, &e, 10); p = e; if (*p == '(') p++; NSMutableDictionary *m = [NSMutableDictionary dictionary]; BOOL all = YES;
        while (*p == '"') { id k = quoted(&p, &all); if (*p == ':') p += 2; id x = object(&p, &all); if (x) [m setObject:x forKey:k]; else all = NO; if (*p == ',') p += 2; else break; }
        while (*p && *p != ')') p++; if (*p) p++; n = whichIs(&p); *s = p; if (have(n)) return have(n); if (!all || (long)[m count] != count) { *whole = NO; made_(m, NO); } bind(n, m); return m;
    }
    if (!strncmp(p, "data", 4) && isdigit(p[4])) { char *e; long count = strtol(p + 4, &e, 10); p = e + 1; NSMutableData *d = [NSMutableData data]; while (isxdigit(p[0]) && isxdigit(p[1])) { char h[3] = {p[0], p[1], 0}; uint8_t v = strtoul(h, 0, 16); [d appendBytes:&v length:1]; p += 2; } while (*p && *p != ')') p++; if (*p) p++; n = whichIs(&p); *s = p; if (have(n)) return have(n); if ((long)[d length] != count) { *whole = NO; made_(d, NO); } bind(n, d); return d; }
    if (!strncmp(p, "date", 4)) { p += 4; n = whichIs(&p); *s = p; if (have(n)) return have(n); o = [NSDate date]; bind(n, o); return o; }
    if (!strncmp(p, "url ", 4)) { p += 4; BOOL all = YES; NSString *t = quoted(&p, &all); n = whichIs(&p); *s = p; if (have(n)) return have(n); if (!all) *whole = NO; o = [NSURL URLWithString:t]; bind(n, o); return o; }
    if (!strncmp(p, "null", 4)) { *s = p + 4; return [NSNull null]; }
    if (!strncmp(p, "styled ", 7)) { p += 7; BOOL all = YES; NSString *t = quoted(&p, &all); n = whichIs(&p); *s = p; if (have(n)) return have(n); if (!all) *whole = NO; o = [[[NSMutableAttributedString alloc] initWithString:t] autorelease]; bind(n, o); return o; }
    if (!strncmp(p, "error ", 6)) { p += 6; BOOL all = YES; NSString *t = quoted(&p, &all); char *e; long code = strtol(p, &e, 10); p = e; n = whichIs(&p); *s = p; if (have(n)) return have(n); o = made_([NSError errorWithDomain:t code:code userInfo:nil], NO); bind(n, o); return o; }
    if (!strncmp(p, "notification ", 13)) { p += 13; BOOL all = YES; NSString *t = quoted(&p, &all); n = whichIs(&p); *s = p; if (have(n)) return have(n); o = made_([NSNotification notificationWithName:t object:nil], NO); bind(n, o); return o; }
    if (!strncmp(p, "indexes", 7)) { char *e; long count = strtol(p + 7, &e, 10); p = e + 1; NSMutableIndexSet *m = [NSMutableIndexSet indexSet]; while (isdigit(*p)) { [m addIndex:strtoul(p, &e, 10)]; p = e; if (*p == ',') p++; } if (*p) p++; n = whichIs(&p); *s = p; if (have(n)) return have(n); if ((long)[m count] != count) *whole = NO; bind(n, m); return m; }
    if (!strncmp(p, "value ", 6)) { p += 6; double v[4]; int k = 0; while (*p && *p != '\t' && *p != 2) { if (*p == '-' || isdigit(*p)) { char *e; double d = strtod(p, &e); if (k < 4) v[k] = d; k++; p = e; } else p++; } n = whichIs(&p); *s = p; if (have(n)) return have(n); o = k == 2 ? [NSValue valueWithSize:NSMakeSize(v[0], v[1])] : k == 4 ? [NSValue valueWithRect:NSMakeRect(v[0], v[1], v[2], v[3])] : nil; if (!o) *whole = NO; return o; }
    *whole = NO; return nil;
}
static const char *fill(const char *type, const char *s, char *at, BOOL *whole) {  // writes the value that this text means for this type
    type = bare(type); Form f = form(type); char *e;
    switch (*type) {
        case '{': { const char *m = inside_of(type); size_t o = 0; if (*s == '{') s++; else *whole = NO;
            while (*m && *m != '}') { if (*m == '"') { m++; while (*m && *m != '"') m++; if (*m) m++; continue; } Form g = form(m); o = (o + g.align - 1) / g.align * g.align; s = fill(m, s, at + o, whole); if (*s == ',') s++; o += g.size; m = after(m); }
            if (*s == '}') s++; return s; }
        case '@': if (type[1] == '?') { static void (^nothing)(void); if (!nothing) nothing = [^{ } copy]; *(id *)at = strncmp(s, "block", 5) ? nil : (id)nothing; return s; } *(id *)at = object(&s, whole); return s;
        case '#': *(id *)at = object(&s, whole); return s;
        case ':': *(SEL *)at = !strcmp(s, "@nil") || *s != '@' ? 0 : sel_registerName(s + 1); return s;
        case 'd': *(double *)at = strtod(s, &e); if (e == s) *whole = NO; return e;
        case 'f': *(float *)at = strtod(s, &e); if (e == s) *whole = NO; return e;
        case '*': if (s[0] == 'c' && s[1] == '"') { char *b = strdup(s + 2); if (*b) b[strlen(b) - 1] = 0; *(char **)at = b; if (strlen(b) >= 60) *whole = NO; } else *(char **)at = NULL; return s;
        case '^': if (!strncmp(s, "nil", 3)) *(void **)at = NULL; else if (!strcmp(s, "out")) { static id room[64]; static int k; k = (k + 1) & 63; room[k] = nil; *(void **)at = &room[k]; } else if (!strcmp(s, "ptr")) *whole = NO; else *(id *)at = object(&s, whole); return s;
    }
    long long v = *s == '-' ? strtoll(s, &e, 10) : (long long)strtoull(s, &e, 10); if (e == s) *whole = NO; memcpy(at, &v, MIN(f.size, 8)); return e;
}

// ---- what the recording calls these objects ----
static void learnIds(const char *text, id o) {  // the last number behind the text is this object's; an array's parts have theirs
    if (!o || !text || !strncmp(text, "nil", 3)) return; const char *last = strrchr(text, 2); if (!last) return; char *e; unsigned long n = strtoul(last + 1, &e, 16);
    if (*text == '<' ? *e == '>' : *e == 0) bind(n, o);
    if (!strncmp(text, "array", 5) && [o isKindOfClass:[NSArray class]] && strtol(text + 5, 0, 10) == (long)[o count]) { const char *p = strchr(text, '(') + 1; for (NSUInteger i = 0; i < [o count] && *p == '<'; i++) { const char *q = strpbrk(p, "\2>"); if (!q || *q != 2) break; bind(strtoul(q + 1, &e, 16), [o objectAtIndex:i]); p = e + 1; if (*p == ',') p += 2; else break; } }
}
static void answerIs(Event *e, const char *type, const void *at) { char b[6000]; Text t = {b, b + sizeof b}; @try { put_value(&t, type, at, 0); } @catch (id x) { put(&t, "!"); } *t.p = 0; say("a %d %s", e->n, b); type = bare(type); if (*type == '@' && type[1] != '?') learnIds(e->answer, *(id *)at); }

// ---- the app's own classes ----
static void calledBack(NSInvocation *i);
static void forward(id self, SEL _cmd, NSInvocation *i) { calledBack(i); }
static const char *typesOf(Class up, SEL q, BOOL meta, Event *e) {
    Method m = meta ? class_getClassMethod(up, q) : class_getInstanceMethod(up, q); if (m) return method_getTypeEncoding(m);
    for (int i = 0; protocols[i]; i++) for (int k = 0; k < 2; k++) { struct objc_method_description d = protocol_getMethodDescription(protocols[i], q, k, !meta); if (d.name && d.types) return d.types; }
    char b[400]; Text t = {b, b + sizeof b}; const char *a = e->answer; put(&t, "%s@:", !a || !strncmp(a, "void", 4) ? "v" : *a == '{' ? strncmp(a, "{{", 2) ? "{CGSize=dd}" : "{CGRect={CGPoint=dd}{CGSize=dd}}" : isdigit(*a) || *a == '-' ? strchr(a, '.') ? "d" : "q" : "@");
    for (int i = 0; i < e->argc; i++) { a = e->args[i]; put(&t, "%s", *a == '{' ? strncmp(a, "{{", 2) ? "{CGSize=dd}" : "{CGRect={CGPoint=dd}{CGSize=dd}}" : isdigit(*a) || *a == '-' ? strchr(a, '.') ? "d" : "q" : !strcmp(a, "ptr") || !strcmp(a, "out") ? "^v" : "@"); }
    *t.p = 0; return strdup(b);
}
static void teachClass(Event *e) {  // a method of the app that macOS called: the class gets it
    BOOL meta = *e->cls == '+'; Class c = objc_getClass(e->cls + 1); if (!c) return; Class up = class_getSuperclass(c), to = meta ? object_getClass(c) : c; const char *types = typesOf(up, e->sel, meta, e); Form f = form(types);
    if (e->sel == @selector(dealloc) || e->sel == @selector(retain) || e->sel == @selector(release) || e->sel == @selector(respondsToSelector:) || e->sel == @selector(methodSignatureForSelector:) || strstr(sel_getName(e->sel), "cxx_")) return;
    class_addMethod(to, e->sel, f.size > 16 ? (IMP)_objc_msgForward_stret : (IMP)_objc_msgForward, types); class_addMethod(to, @selector(forwardInvocation:), (IMP)forward, "v@:@");
}
static void makeClass(char **chain, int n) {  // from the oldest parent that is missing down to the class
    Class up = nil; int i = 0; for (; i < n; i++) if ((up = objc_getClass(chain[i]))) break; if (!up) { up = [NSObject class]; i = n; }
    while (--i >= 0) { Class c = objc_allocateClassPair(up, chain[i], 0); if (!c) return; objc_registerClassPair(c); if (nmade < 6000) made[nmade++] = (uintptr_t)c; up = c; }
}

// ---- playing ----
static BOOL borrowed(id me, SEL q, BOOL meta, NSInvocation *i); static void play(Event *e);
static void giveBack(Event *e, NSInvocation *i) {
    const char *t = [[i methodSignature] methodReturnType]; char b[256] = {0}; BOOL whole = YES; if (*bare(t) == 'v' || form(t).size > 256) return;
    if (e && e->from) { [i setReturnValue:e->from]; free(e->from); e->from = NULL; return; }  // the app gave on what its parent class said
    if (e && e->answer && strcmp(e->answer, "void")) fill(t, e->answer, b, &whole); [i setReturnValue:b];
}
static BOOL partOfBorrowed(Event *e) { for (; e; e = e->up) if (e == lent) return lent != NULL; return NO; }
static void calledBack(NSInvocation *i) {
    if (!pthread_main_np()) return; id me = [i target]; SEL q = [i selector]; Class c = object_getClass(me); BOOL meta = class_isMetaClass(c); Event *f = now, *hit = NULL; int at = 0; [me retain];
    for (Event *w = f; w && !hit; w = w->kind == 'm' && w != f ? NULL : w->up) for (int k = 0; k < w->kids; k++) { Event *x = w->kid[k]; if (task && !w->up && x->n >= horizon) break; if (x->kind == 'c' && !x->used && x->sel == q && (!have(x->who) || have(x->who) == me) && [me isKindOfClass:objc_getClass(x->cls + 1) ?: [NSObject class]]) { hit = x; at = k; break; } }
    if (!hit && task && borrowed(me, q, meta, i)) return;
    if (!hit) {  // macOS didn't call this here: the superclass answers, if it can
        say("x %s %s %d", class_getName(c), sel_getName(q), now ? now->n : -1); Class up = c; IMP mine = class_getMethodImplementation(c, q), other = NULL; while ((up = class_getSuperclass(up))) { other = class_getMethodImplementation(up, q); if (class_respondsToSelector(up, q) && other != mine) break; }
        if (up) [i invokeUsingIMP:other]; else giveBack(NULL, i); return;
    }
    hit->used = YES; idle = NO; say("c %d", hit->n); if (!task) bind(hit->who, me); NSMethodSignature *s = [i methodSignature];
    for (int k = 0; k < hit->argc && k + 2 < (int)[s numberOfArguments]; k++) if (*bare([s getArgumentTypeAtIndex:k + 2]) == '@' && bare([s getArgumentTypeAtIndex:k + 2])[1] != '?') { id o = nil; [i getArgument:&o atIndex:k + 2]; learnIds(hit->args[k], o); }
    Event *was = now; NSMutableDictionary *in = ctx; int b = borrowing; if (!partOfBorrowed(hit)) { ctx = nil; borrowing = 0; } bind(hit->who, me); hit->live = i; now = hit; play(hit); now = was; giveBack(hit, i); hit->live = nil; ctx = in; borrowing = b;
}
#include "task.inc"
static void without(Event *e, BOOL cause) {  // macOS called the app here and Darling didn't: the app's part is played all the same, so that the rest finds what it left behind
    e->used = YES; say("%c %d", cause ? 'l' : 'u', e->n); BOOL whole = YES; if (!have(e->who) && *e->cls == '-') standIn(e->cls + 1, e->who); for (int k = 0; k < e->argc; k++) { const char *s = e->args[k]; if (!isdigit(*s) && *s != '{' && *s != '-') object(&s, &whole); }
    Event *was = now; now = e; play(e); now = was;
}
static void play(Event *e) { for (int k = 0; k < e->kids; k++) { Event *x = e->kid[k]; if (x->used) continue; if (x->kind == 'm') { x->used = YES; perform(x); } else without(x, NO); } }
static void finish(Event *e) { for (int k = 0; k < e->kids; k++) { Event *x = e->kid[k]; if (x->used) continue; if (x->kind == 'm') { x->used = YES; perform(x); } else without(x, YES); } }

static void unsure(Event *e) { id o = *e->cls == '+' ? nil : have(e->who); if (o && *e->answer == 'v' && ([o isKindOfClass:[NSArray class]] || [o isKindOfClass:[NSDictionary class]] || [o isKindOfClass:[NSString class]] || [o isKindOfClass:[NSData class]] || [o isKindOfClass:[NSSet class]])) made_(o, NO); }  // a change that couldn't be made: what it holds is not what it held on macOS
static void taught(Event *e) { unsure(e);  // it couldn't be asked, or the answer is of no use: what follows gets the thing that macOS gave, where it can be made
    const char *s = e->answer; BOOL whole = YES; if (s && *s && *s != '<') object(&s, &whole);
    else if (s && *s == '<' && !strncmp(sel_getName(e->sel), "init", 4) == 0) { }
}
static BOOL runs(Event *e) { const char *s = sel_getName(e->sel); return !strcmp(s, "run") || !strncmp(s, "runModal", 8) || !strcmp(s, "runUntilDate:") || !strncmp(s, "runMode:", 8) || !strcmp(s, "beginModalSessionForWindow:") || !strncmp(s, "nextEventMatchingMask:", 22); }
static BOOL passedOn(Event *e, int k, int count, const char *t, void *to) {  // what the app only hands on from its caller is what Darling handed to it, not what macOS did: the same message to super, a rectangle or a broken number that reads the same
    Event *c = e->up; if (!c || c->kind != 'c' || !c->live) return NO; NSMethodSignature *s = [c->live methodSignature]; int n = (int)[s numberOfArguments] - 2, j = -1; const char *v = e->args[k]; BOOL telling = *v == '{' || strchr(v, '.');
    if (e->super && e->sel == c->sel && k < n) j = k; else if (telling) for (int x = 0; x < c->argc && x < n; x++) if (!strcmp(c->args[x], v)) j = x;
    if (j < 0 || strcmp(bare([s getArgumentTypeAtIndex:j + 2]), bare(t))) return NO; [c->live getArgument:to atIndex:j + 2]; return YES;
}
static void perform(Event *e) {
    if (clockNow() > limit) { say("limit"); _exit(0); }
    for (int i = 0; i < skips; i++) if (skipped[i] == e->n) { say("- %d ends", e->n); taught(e); finish(e); return; }
    const char *name = sel_getName(e->sel), *c = e->cls; id me = nil; Class from = nil; BOOL whole = YES; Event *was = now;
    @autoreleasepool { @try {
        if (*c == '+') { me = classNamed(c + 1); if (!me) { say("- %d no class %s", e->n, c + 1); goto out; } }
        else {
            if (!strncmp(name, "init", 4)) {  // alloc leaves no trace: the object begins here
                const char *a = e->answer; char b[300]; Class k = nil; if (a && *a == '<') { size_t n = strcspn(a + 1, "\2>"); snprintf(b, sizeof b, "%.*s", (int)MIN(n, 299), a + 1); if (e->super) k = objc_getClass(b); }
                if (!k) k = objc_getClass(c); if (!k) { say("- %d no class %s", e->n, c); goto out; } if (e->super && a && (me = fromNib(k, e->who))) { say("- %d by the nib", e->n); me = nil; now = e; finish(e); now = was; return; } id begun = task && e->super && was && was->kind == 'c' && !strncmp(sel_getName(was->sel), "init", 4) ? have(e->who) : nil; me = begun ?: [k alloc]; bind(e->who, me);
            } else { me = have(e->who); if (!me && e->self) { const char *s = e->self; BOOL all = YES; me = object(&s, &all); if (!all) me = nil; bind(e->who, me); } if (!me) me = found(c, e->who) ?: standIn(c, e->who); }
            if (!me) { say("- %d nobody", e->n); goto out; }
            if (isEmpty(me)) say("s %d", e->n);
            if (e->super) { from = objc_getClass(c); if (!from) { say("- %d no class %s", e->n, c); goto out; } }
        }
        if (e->sel == @selector(release) || e->sel == @selector(autorelease) || e->sel == @selector(retain) || e->sel == @selector(dealloc)) { say("- %d counts", e->n); goto out; }  // the app keeps things without a message too: its count is not ours
        NSMethodSignature *s = from ? [from instanceMethodSignatureForSelector:e->sel] : [me methodSignatureForSelector:e->sel];
        if (!s || (!from && ![me respondsToSelector:e->sel])) { say("a %d absent", e->n); goto out; }
        NSInvocation *i = [NSInvocation invocationWithMethodSignature:s]; [i setTarget:me]; [i setSelector:e->sel]; int count = [s numberOfArguments] - 2; if (e->argc < count) { say("- %d arguments", e->n); goto out; }
        if ((strstr(name, "Objects:") && strstr(name, "count:")) || strstr(name, "Format:") || !strcmp(name, "arrayWithObjects:") || !strcmp(name, "setWithObjects:") || !strcmp(name, "dictionaryWithObjectsAndKeys:") || !strncmp(name, "initWithObjects", 15)) { say("- %d argument", e->n); goto out; }  // a list of values that the recording doesn't hold
        for (int k = 0; k < count; k++) { char b[256] = {0}; const char *t = [s getArgumentTypeAtIndex:k + 2]; BOOL all = YES; if (form(t).size > 256) { say("- %d argument", e->n); goto out; } if (task && passedOn(e, k, count, t, b)) { [i setArgument:b atIndex:k + 2]; continue; } fill(t, e->args[k], b, &all); if (!all) whole = NO; [i setArgument:b atIndex:k + 2]; }
        if (!whole) { say("- %d argument", e->n); goto out; }
        say("@%d", e->n); now = e; idle = NO; alarm(runs(e) ? 2 : 1); if (from) [i invokeUsingIMP:class_getMethodImplementation(*c == '+' ? object_getClass(from) : from, e->sel)]; else [i invoke];
        alarm(was && runs(was) ? 2 : 1); const char *t = [s methodReturnType]; if (*bare(t) == 'v') say("a %d void", e->n); else { char b[256] = {0}; if (form(t).size <= 256) { [i getReturnValue:b]; if (!strncmp(name, "init", 4)) bind(e->who, *(id *)b); if (task && e->super && e->up && e->up->live && e->up->sel == e->sel && !strcmp(e->answer, e->up->answer)) { free(e->up->from); e->up->from = malloc(256); memcpy(e->up->from, b, 256); } answerIs(e, t, b); } }
        now = e; finish(e); now = was; return;
    } @catch (NSException *x) { say("a %d raises %s", e->n, [x respondsToSelector:@selector(name)] ? [[x name] UTF8String] : "?"); } }
out:
    if (*c != '+' && !strncmp(name, "init", 4) && [living objectForKey:@(e->who)]) {  // it was allocated and never became anything: one made without arguments stands in for it
        [living removeObjectForKey:@(e->who)]; id o = nil; const char *a = e->answer; if (a && *a == '<') @try { Class k = object_getClass(me); if (![k isSubclassOfClass:[NSEvent class]]) o = [[k alloc] init]; } @catch (id x) { o = nil; } if (o) { say("m %d", e->n); bind(e->who, o); }
    }
    taught(e); now = e; finish(e); now = was;
}

// ---- the loop: while the app waits for events, what macOS called next gets its time to come by itself; then it is played without Darling ----
static NSRect belowMenuBar(id self, SEL _cmd) { NSRect r = [self frame]; if (NSEqualPoints(r.origin, NSZeroPoint)) r.size.height -= 30; return r; }  // the recorded Mac's: whether a screen has a bar is the desktop's matter
@interface Conductor : NSObject @end
@implementation Conductor
+ (void)tick:(NSTimer *)t {
    static int waited; if (!now || !runs(now)) return; alarm(2);  // a loop that turns is no hang
    for (;;) {
        if (clockNow() > limit) { say("limit"); _exit(0); } Event *next = NULL; for (int k = 0; k < now->kids; k++) if (!now->kid[k]->used) { next = now->kid[k]; break; }
        if (task && now->up == NULL && taskTick(next)) return; if (!next) break; if (next->kind == 'm') { next->used = YES; Event *was = now; perform(next); now = was; idle = NO; continue; }  // what a block or a timer of the app did
        if (!idle) { idle = YES; waited = 0; return; } if (++waited < 2) return; idle = NO; without(next, NO); return;
    }
    const char *s = sel_getName(now->sel); long code = now->answer ? strtol(now->answer, 0, 10) : 0;
    static Event *stopped; static int again; if (stopped != now) again = 0; if (again++ % 20) { stopped = now; return; } stopped = now;  // again: with a modal session left open, stop: ends that one first
    if (!strcmp(s, "run")) { [NSApp stop:nil]; if (again >= 60) { Ivar v = class_getInstanceVariable([NSApplication class], "_running"); if (v) *((char *)NSApp + ivar_getOffset(v)) = NO; } } else if (!strncmp(s, "runModal", 8)) [NSApp stopModalWithCode:code]; else if (strncmp(s, "nextEvent", 9)) return; [NSApp postEvent:[NSEvent otherEventWithType:NSApplicationDefined location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil subtype:0 data1:0 data2:0] atStart:NO];
}
@end

int main(int argc, char **argv) {
    fillProtocols(); class_replaceMethod([NSScreen class], @selector(visibleFrame), (IMP)belowMenuBar, "{CGRect={CGPoint=dd}{CGSize=dd}}@:"); pipe(hole); known = calloc(KNOWN, sizeof *known); NSAutoreleasePool *pool = [NSAutoreleasePool new]; living = [NSMutableDictionary new]; task = getenv("TASK") != NULL; numbered = CFSetCreateMutable(NULL, 0, NULL); limit = clockNow() + atof(getenv("PLAY_LIMIT") ?: "20");
    for (char *s = getenv("SKIP") ? strdup(getenv("SKIP")) : NULL; s && *s && skips < 400;) { skipped[skips++] = strtol(s, &s, 10); if (*s == ',') s++; }
    FILE *in = fopen(getenv("PLAY"), "r"); unsetenv("PLAY"); unsetenv("SKIP"); unsetenv("PLAY_LIMIT"); char *line = NULL; size_t room = 0; Event *root = calloc(1, sizeof *root), *in_ = root; root->n = -1; root->kind = 'c'; if (!in) return 2; NSMutableArray *late = [NSMutableArray array];
    while (getline(&line, &room, in) > 0) {
        line[strcspn(line, "\n")] = 0; char *l = strdup(line), *f[40]; int n = 0; for (char *p = l; p && n < 40; n++) { f[n] = p; if ((p = strchr(p, '\t'))) *p++ = 0; }
        if (*l == '.') { in_ = in_->up; continue; } if (*l == 'k') { if (!objc_getClass(f[1])) makeClass(f + 1, n - 1); continue; }
        Event *e = calloc(1, sizeof *e); e->kind = *l; e->n = atoi(f[1]); e->who = strtoul(f[2], 0, 16); e->super = *f[3] == '1'; e->cls = f[4]; e->sel = sel_registerName(f[5]); e->self = *f[6] ? f[6] : NULL; e->answer = f[7]; e->argc = n - 8; e->args = calloc(MAX(e->argc, 1), sizeof(char *)); for (int k = 0; k < e->argc; k++) e->args[k] = f[8 + k];
        e->up = in_; if (in_->kids == in_->room) in_->kid = realloc(in_->kid, (in_->room = in_->room * 2 + 4) * sizeof(Event *)); in_->kid[in_->kids++] = e; in_ = e; if (e->kind == 'c') [late addObject:[NSValue valueWithPointer:e]];
    }
    for (NSValue *v in late) teachClass([v pointerValue]); if (task) taskBegins(late);
    [NSTimeZone setDefaultTimeZone:[NSTimeZone timeZoneWithName:@"America/Los_Angeles"]];
    NSTimer *t = [NSTimer timerWithTimeInterval:0.002 target:[Conductor class] selector:@selector(tick:) userInfo:nil repeats:YES]; for (NSString *m in @[NSDefaultRunLoopMode, NSModalPanelRunLoopMode, NSEventTrackingRunLoopMode]) [[NSRunLoop currentRunLoop] addTimer:t forMode:m];
    now = root; root->sel = sel_registerName("run"); BOOL loops = NO; for (int k = 0; k < root->kids; k++) if (root->kid[k]->kind == 'm' && (!strcmp(sel_getName(root->kid[k]->sel), "run"))) loops = YES;
    if (!loops) {  // the app was started by NSApplicationMain, which no message shows: first what the app said before the system called it, then the loop
        BOOL named = NO; Event *first = NULL; for (int k = 0; k < root->kids; k++) { Event *x = root->kid[k]; if (x->sel == @selector(setDelegate:) && strstr(x->cls, "Application")) named = YES; if (x->kind == 'c' && !first && !strncmp(sel_getName(x->sel), "application", 11)) first = x; }
        if (first) {
            for (int k = 0; k < root->kids && root->kid[k] != first; k++) { Event *x = root->kid[k]; if (x->kind == 'm') { x->used = YES; perform(x); } else if (!x->used) without(x, NO); }
            NSApplication *a = [NSApplication sharedApplication]; id d = have(first->who) ?: [a delegate]; if (!named && ![a delegate]) { if (!d) { d = [[objc_getClass(first->cls + 1) alloc] init]; bind(first->who, d); } say("d %s", first->cls + 1); [a setDelegate:d]; }  // what the app's nib does
            now = root; [a run];
        }
    }
    play(root); say("end"); [pool drain]; return 0;
}

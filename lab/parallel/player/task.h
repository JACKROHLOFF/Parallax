// task.h, task.inc: a whole task in the player. The app's real windows and menus come from its own nibs, Darling's document machinery, text, keys and files do the work, and a person's acts are sent as events. The app's classes answer from the recording: at the recorded
// place when the call comes there, otherwise from another place where the same method was called ("borrowed"): an object made later than the recorder spoke stands in the place of a recorded one, and what belongs to that one is found in its own document.
static BOOL task; static int horizon;  // horizon: what the recording holds from there on belongs to a later act
 static NSMutableDictionary *ctx, *living; static CFMutableSetRef numbered; static NSMutableArray *ctxs, *born;
static unsigned long ctxRoot(void) { return [[ctx objectForKey:@0] unsignedLongValue]; }
static void bind(unsigned long n, id o); static id have(unsigned long n);
static const char *plainName(const char *c) { return strncmp(c, "NSKVONotifying_", 15) ? c : c + 15; }
static BOOL inCtx(NSDictionary *c, id o) { for (NSNumber *k in c) if ([k unsignedLongValue] && [[c objectForKey:k] nonretainedObjectValue] == o) return YES; return NO; }
static void viewsOf(NSView *v, NSMutableArray *to) { [to addObject:v]; if ([v isKindOfClass:[NSTextView class]]) { id s = [(NSTextView *)v textStorage], l = [(NSTextView *)v layoutManager], c = [(NSTextView *)v textContainer]; if (s) [to addObject:s]; if (l) [to addObject:l]; if (c) [to addObject:c]; } for (NSView *x in [v subviews]) viewsOf(x, to); }
static void windowOf(NSWindow *w, NSMutableArray *to) { if (!w) return; [to addObject:w]; if ([w toolbar]) [to addObject:[w toolbar]]; NSView *v = [w contentView]; while ([v superview]) v = [v superview]; if (v) viewsOf(v, to); }
static void documentOf(NSDocument *d, NSMutableArray *to) { [to addObject:d]; if ([d undoManager]) [to addObject:[d undoManager]]; for (NSWindowController *c in [d windowControllers]) { [to addObject:c]; if ([c isWindowLoaded]) windowOf([c window], to); } }
static NSArray *around(void) {  // what a number may mean, the newest first; inside a borrowed part only what belongs to the document it is played for
    NSMutableArray *a = [NSMutableArray array]; id owner = ctx ? [[ctx objectForKey:[ctx objectForKey:@0]] nonretainedObjectValue] : nil;
    if ([owner isKindOfClass:[NSDocument class]]) { documentOf(owner, a); return a; }
    if (NSApp) { for (NSDocument *d in [[[NSDocumentController sharedDocumentController] documents] reverseObjectEnumerator]) documentOf(d, a); if ([NSApp delegate]) [a addObject:[NSApp delegate]]; for (NSWindow *w in [[NSApp windows] reverseObjectEnumerator]) windowOf(w, a); }
    for (NSValue *v in [born reverseObjectEnumerator]) [a addObject:[v nonretainedObjectValue]]; return a;
}
static id found(const char *cls, unsigned long n) {
    static BOOL busy; if (!task || !n || *cls == '+' || busy) return nil; cls = plainName(cls); if (!objc_getClass(cls)) return nil; busy = YES; id hit = nil;
    for (id o in around()) if (!strcmp(plainName(object_getClassName(o)), cls) && !(ctx ? inCtx(ctx, o) : CFSetContainsValue(numbered, o))) { hit = o; break; }
    busy = NO; if (!hit && ctx) hit = [[living objectForKey:@(n)] nonretainedObjectValue]; if (hit) { say("f %lx %s", n, cls); bind(n, hit); } return hit;
}
static id fromNib(Class k, unsigned long n) { if (!task || ctx) return nil; for (NSValue *v in born) { id o = [v nonretainedObjectValue]; if (object_getClass(o) == k && !CFSetContainsValue(numbered, o)) { bind(n, o); return o; } } return nil; }
static struct Event *lent; static BOOL partOfBorrowed(struct Event *e);  // lent: the example that is being played for another object

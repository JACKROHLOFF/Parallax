// explore.m: rides inside of an application (DYLD_INSERT_LIBRARIES), tries every menu item and control that it finds once,
// and writes down what each one did. It knows no application and nothing about the system below it, so the same library
// gives the same kind of answers on macOS and on a compatibility layer, and the two can be held against each other.
//
// Environment:
//   PARALLAX_ANSWERS  the file for the answers, one JSON object per line (without it the library does nothing)
//   PARALLAX_DONE     a file with names of functions, one per line, that are not to be tried again; "+NAME" if that one opened
//                     a window and is to open it once more, for the controls in it. So an application that died can be gone on with.
//   PARALLAX_MOST     how many functions at most (default 200)
//   PARALLAX_WAIT     milliseconds from the start of the event loop to the first function (default 3000)
//   PARALLAX_BREAK    a method, "-[NSMenuItem title]", that does nothing and gives back 0 from the start: planted damage
//
// Answers:
//   {"loaded": "..."}                         written before the application's own first line
//   {"ready": "..."}                          the application's event loop runs
//   {"begin": FUNCTION}                       written before a function is tried, so that a death has a name
//   {"did": FUNCTION, "effects": [...]}       what could be seen to change
//   {"left out": FUNCTION, "why": "..."}      nothing is dropped in silence
//   {"exception": NAME, "reason": "..."}      an exception that reached the event loop or ended the program
//   {"fault": SIGNAL}, {"frame": "..."}       a signal that ends the program, and who called whom, innermost first
//   {"stuck": FUNCTION}                       since then the application no longer answers; nothing more is tried
//   {"finished": N}
//
// A function is named by the way to it: "menu Edit > Find…", "menu File > Open… / button Cancel". To try one inside of a
// window that another one opens, the way is walked again from the application's first state.
#include "cocoa.h"

enum { DEEPEST = 2, LONGEST = 70 };

static int answers = -1;
static NSMutableArray *effects;     // what was told from outside of the views since the last function began
static NSArray *firstWindows;
static BOOL exploring;

// ---- Writing ----

static void put(const char *text) {
    size_t left = strlen(text);
    while (left) {
        ssize_t n = write(answers, text, left);
        if (n <= 0) return;
        text += n, left -= (size_t)n;
    }
}

/// S as a JSON string, written by hand: the system's own JSON may be what is broken.
static NSString *quoted(NSString *s) {
    const unsigned char *from = (const unsigned char *)[s UTF8String];
    char out[2400]; size_t n = 0;
    out[n++] = '"';
    for (; from && *from && n < sizeof(out) - 16; from++) {
        if (*from == '"' || *from == '\\') out[n++] = '\\', out[n++] = (char)*from;
        else if (*from < 32) n += (size_t)snprintf(out + n, 8, "\\u%04x", *from);
        else out[n++] = (char)*from;
    }
    out[n++] = '"', out[n] = 0;
    return [NSString stringWithUTF8String: out] ?: @"\"?\"";
}

static void answer(NSString *key, NSString *value, NSString *more) {
    put([[NSString stringWithFormat: @"{%@: %@%@}\n", quoted(key), value, more ?: @""] UTF8String]);
}

/// One line, not too long, digits as #: a clock or a counter must not look like an effect of every function.
static NSString *brief(id o) {
    if (o == nil || ![o isKindOfClass: [NSString class]]) return @"";
    const char *from = [o UTF8String];
    char out[LONGEST * 4 + 8]; size_t n = 0; int letters = 0; BOOL gap = NO;
    for (; from && *from && letters < LONGEST; from++) {
        unsigned char c = (unsigned char)*from;
        if (c <= ' ') { gap = n > 0; continue; }
        if (gap) out[n++] = ' ', letters++, gap = NO;
        BOOL digit = c >= '0' && c <= '9';
        if (digit && n && out[n - 1] == '#') continue;
        if ((c & 0xC0) != 0x80) letters++;
        out[n++] = digit ? '#' : (char)c;
    }
    while (from && ((unsigned char)*from & 0xC0) == 0x80) out[n++] = *from++; // the rest of the last letter
    out[n] = 0;
    return [NSString stringWithUTF8String: out] ?: @"";
}

static void tell(NSString *effect) {
    if (exploring) [effects addObject: effect];
}

// ---- What would lead outside is told and not done, on every system alike ----

static NSString *nameOf(id o) { return brief([o isKindOfClass: [NSString class]] ? o : [o description]); }
static BOOL outside1(id self, SEL _cmd, id what) { tell([@"wants to open " stringByAppendingString: nameOf(what)]); return NO; }
static BOOL outside2(id self, SEL _cmd, id what, id with) { return outside1(self, _cmd, what); }
static void outsideLater(id self, SEL _cmd, id what, id how, id block) { outside1(self, _cmd, what); }
static void quits(id self, SEL _cmd, id sender) { tell(@"wants to quit"); }

static void replace(const char *class, const char *selector, IMP with) {
    Method m = class_getInstanceMethod(objc_getClass(class), sel_registerName(selector));
    if (m) method_setImplementation(m, with);
}

static IMP reported;
static void reports(id self, SEL _cmd, NSException *e) {
    answer(@"exception", quoted([e name]), [@", \"reason\": " stringByAppendingString: quoted(brief([e reason]))]);
    ((void (*)(id, SEL, id))reported)(self, _cmd, e);
}

// ---- Planted damage ----

static long nothing(id self, SEL _cmd) { return 0; }
static double nothingReal(id self, SEL _cmd) { return 0; }

static void damage(const char *what) { // -[Class selector]
    char class[200] = {0}, selector[300] = {0}; int i = 0, j = 0;
    const char *p = what + 2;
    if (strlen(what) < 6 || (what[0] != '-' && what[0] != '+') || what[1] != '[') { answer(@"not broken", quoted(@"not of the form -[Class selector]"), nil); return; }
    while (*p && *p != ' ' && i < 199) class[i++] = *p++;
    while (*p == ' ') p++;
    while (*p && *p != ']' && j < 299) selector[j++] = *p++;
    Class c = objc_getClass(class);
    Method m = what[0] == '-' ? class_getInstanceMethod(c, sel_registerName(selector)) : class_getClassMethod(c, sel_registerName(selector));
    char kind = m ? method_getTypeEncoding(m)[0] : 0;
    if (!m || kind == '{' || kind == '(') { answer(@"not broken", quoted(m ? @"gives back a structure" : @"there is no such method"), nil); return; }
    method_setImplementation(m, kind == 'd' || kind == 'f' ? (IMP)nothingReal : (IMP)nothing);
    answer(@"broken", quoted([NSString stringWithUTF8String: what]), nil);
}

// ---- Who called whom when the program dies. Only calls that are safe in a signal handler, one line at a time ----

static void frame(unsigned long at) {
    char line[900]; Dl_info in = {0};
    if (dladdr((void *)at, &in) && in.file) {
        const char *file = strrchr(in.file, '/');
        snprintf(line, sizeof(line), "{\"frame\": \"%.120s %.600s\"}\n", file ? file + 1 : in.file, in.symbol ?: "?");
    } else
        snprintf(line, sizeof(line), "{\"frame\": \"?\"}\n");
    put(line);
}

static void fault(int number, void *info, void *context) {
    char line[60];
    snprintf(line, sizeof(line), "{\"fault\": %d}\n", number);
    put(line);
    char *machine = *(char **)((char *)context + 48); // ucontext_t.uc_mcontext
    unsigned long *registers = (unsigned long *)(machine + 16); // after the exception state
#if defined(__x86_64__)
    unsigned long at = registers[16], base = registers[6];
#else
    unsigned long at = registers[32], base = registers[29];
    frame(at), at = registers[30];
#endif
    for (int i = 0; i < 24; i++) {
        frame(at);
        unsigned long *next = (unsigned long *)base;
        if (base < 4096 || (base & 7)) break;
        at = next[1];
        if (next[0] <= base || next[0] - base > 1 << 20 || !at) { if (at) frame(at); break; }
        base = next[0];
    }
    raise(number); // the handler is gone by now (SA_RESETHAND)
}

// ---- Looking ----

static NSApplication *application(void) {
    static id *app; // AppKit's NSApp. Looked for by name: a program without AppKit has to start with this library too.
    if (!app) app = dlsym(RTLD_DEFAULT, "NSApp");
    return app ? *app : nil;
}

static BOOL is(id o, const char *class) { Class c = objc_getClass(class); return c && [o isKindOfClass: c]; }
static BOOL can(id o, const char *selector) { return [o respondsToSelector: sel_registerName(selector)]; }
static id ask(id o, const char *selector) { SEL s = sel_registerName(selector); return [o respondsToSelector: s] ? [o performSelector: s] : nil; }

static NSString *kindOf(id v) {
    static const char *const kinds[][2] = {{"NSPopUpButton", "popup"}, {"NSButton", "button"}, {"NSSlider", "slider"}, {"NSSegmentedControl", "segments"}, {"NSTableView", "table"},
        {"NSTabView", "tabs"}, {"NSTextView", "text"}, {"NSTextField", "field"}, {"NSToolbarItem", "tool"}, {"NSControl", "control"}};
    for (unsigned i = 0; i < sizeof(kinds) / sizeof(*kinds); i++)
        if (is(v, kinds[i][0])) return [NSString stringWithUTF8String: kinds[i][1]];
    return nil;
}

/// What a person would call it: its words, or else its accessibility label or tool tip, or else its action.
static NSString *titleOf(id v) {
    NSString *t = @"";
    if (is(v, "NSButton") && !is(v, "NSPopUpButton")) t = brief([v title]);
    else if (is(v, "NSToolbarItem")) t = brief([v label]);
    if (![t length]) t = brief(ask(v, "accessibilityLabel"));
    if (![t length]) t = brief(ask(v, "toolTip"));
    if (![t length] && can(v, "action") && [v action]) t = [NSString stringWithFormat: @"[%s]", (const char *)(void *)[v action]];
    return t;
}

/// What it shows now, where that may change. A button that doesn't show its state has none to tell, and a password stays where it is.
static NSString *stateOf(id v) {
    if (is(v, "NSSecureTextField")) return @"";
    if (is(v, "NSPopUpButton")) return brief([v titleOfSelectedItem]);
    if (is(v, "NSButton")) return [[v cell] showsStateBy] && [v state] ? @"on" : @"";
    if (is(v, "NSTextView")) return brief([v string]);
    if (is(v, "NSSegmentedControl")) return brief([v labelForSegment: [v selectedSegment] < 0 ? 0 : [v selectedSegment]]);
    if (is(v, "NSTabView")) return brief([[v selectedTabViewItem] label]);
    if (is(v, "NSTableView")) return [NSString stringWithFormat: @"%s, %s", [v numberOfRows] ? "rows" : "empty", [v selectedRow] < 0 ? "none selected" : "one selected"];
    if (is(v, "NSSlider")) return [NSString stringWithFormat: @"at %d %%", (int)(100 * ([v doubleValue] - [v minValue]) / ([v maxValue] - [v minValue] ?: 1))];
    if (is(v, "NSTextField")) return brief([v stringValue]);
    return @"";
}

static void collect(id v, NSMutableArray *into, int depth) {
    if (depth > 60 || [into count] > 2000 || (can(v, "isHiddenOrHasHiddenAncestor") && [v isHiddenOrHasHiddenAncestor])) return;
    if (kindOf(v)) [into addObject: v];
    if (is(v, "NSPopUpButton") || !can(v, "subviews")) return;
    for (id sub in [v subviews]) collect(sub, into, depth + 1);
}

static NSArray *thingsIn(NSWindow *w) {
    NSMutableArray *all = [NSMutableArray array];
    for (id item in [[w toolbar] visibleItems]) [all addObject: item];
    if ([w contentView]) collect([w contentView], all, 0);
    return all;
}

static NSArray *visibleWindows(void) {
    NSMutableArray *all = [NSMutableArray array];
    for (NSWindow *w in [application() windows]) {
        NSRect r = [w frame];
        if ([w isVisible] && r.size.width >= 20 && r.size.height >= 20) [all addObject: w];
    }
    return all;
}

static NSString *windowName(NSWindow *w) {
    NSString *t = brief([w title]);
    return [t length] ? [NSString stringWithFormat: @"window '%@'", t] : [NSString stringWithFormat: @"a window without a title (%s)", class_getName([w class])];
}

/// All that can be seen, in words, each line once: the difference of two of these is what a function did.
static NSArray *look(void) {
    NSMutableArray *seen = [NSMutableArray array];
    for (NSWindow *w in visibleWindows()) {
        NSString *name = windowName(w);
        [seen addObject: name];
        for (id v in thingsIn(w)) {
            NSString *title = titleOf(v), *state = stateOf(v), *text = [NSString stringWithFormat: @"%@%s%@%s%@ in %@", kindOf(v), [title length] ? " " : "", title, [state length] ? ": " : "", state, name];
            if (([title length] || [state length]) && ![seen containsObject: text]) [seen addObject: text];
        }
    }
    return seen;
}

// ---- What there is to try. A function: @[way there (functions), kind, name, number among those of the same name] ----

static BOOL leadsOut(NSString *name, SEL action) {
    static const char *const actions[] = {"terminate:", "hide:", "hideOtherApplications:", "unhideAllApplications:", "performMiniaturize:", "miniaturizeAll:", "toggleFullScreen:", "startDictation:", "orderFrontCharacterPalette:"};
    for (unsigned i = 0; action && i < sizeof(actions) / sizeof(*actions); i++)
        if (action == sel_registerName(actions[i])) return YES;
    return [[name lowercaseString] hasPrefix: @"uninstall"];
}

static NSString *called(NSArray *f) {
    NSString *name = [NSString stringWithFormat: @"%@ %@", [f objectAtIndex: 1], [f objectAtIndex: 2]];
    NSString *number = [f lastObject];
    if (![number isEqual: @"1"]) name = [NSString stringWithFormat: @"%@ (%@)", name, number];
    return [[f objectAtIndex: 0] count] ? [NSString stringWithFormat: @"%@ / %@", called([[f objectAtIndex: 0] lastObject]), name] : name;
}

static void add(NSMutableArray *to, NSArray *way, NSString *kind, NSString *name) {
    int number = 1;
    for (NSArray *f in to)
        if ([[f objectAtIndex: 1] isEqual: kind] && [[f objectAtIndex: 2] isEqual: name]) number++;
    [to addObject: @[way, kind, name, [NSString stringWithFormat: @"%d", number]]];
}

/// Goes through the menus; with WANTED it performs that item instead of listing. Gives back whether it was there.
static BOOL menus(NSMenu *menu, NSString *path, NSMutableArray *into, NSString *wanted, int depth) {
    if (!menu || depth > 6) return NO;
    [menu update];
    NSInteger i = -1;
    for (NSMenuItem *item in [menu itemArray]) {
        i++;
        NSString *title = brief([item title]), *name = [path length] ? [NSString stringWithFormat: @"%@ > %@", path, title] : title;
        if ([item isSeparatorItem] || [item isHidden] || ![title length] || [title isEqual: @"Services"]) continue;
        if ([item submenu]) {
            if (menus([item submenu], name, into, wanted, depth + 1)) return YES;
        } else if (wanted) {
            if (![name isEqual: wanted] || ![item isEnabled]) continue;
            [menu performActionForItemAtIndex: i];
            return YES;
        } else if (leadsOut(title, [item action]))
            answer(@"left out", quoted([@"menu " stringByAppendingString: name]), @", \"why\": \"would end or hide the application\"");
        else if ([item isEnabled])
            add(into, @[], @"menu", name);
        else
            answer(@"off", quoted([@"menu " stringByAppendingString: name]), nil);
    }
    return NO;
}

static BOOL usable(id v) {
    if (is(v, "NSTextField")) return [v isEditable] && [v isEnabled];
    if (is(v, "NSTextView")) return NO;
    if (is(v, "NSTabView")) return [[v tabViewItems] count] > 1;
    if (is(v, "NSTableView")) return [v numberOfRows] > 0;
    if (is(v, "NSToolbarItem")) return [v action] && [v isEnabled];
    return kindOf(v) && ![kindOf(v) isEqual: @"control"] && [v isEnabled];
}

static NSString *placeName(NSWindow *w, id v) {
    NSString *title = titleOf(v);
    return [NSString stringWithFormat: @"%@ in %@", [title length] ? title : @"without a name", windowName(w)];
}

static void controls(NSArray *windows, NSArray *way, NSMutableArray *into) {
    NSMutableArray *some = [NSMutableArray array];
    for (NSWindow *w in windows)
        for (id v in thingsIn(w))
            if (usable(v)) add(some, way, kindOf(v), placeName(w, v));
    for (int tabs = 0; tabs < 2; tabs++) // the change to another tab comes last: it takes the controls of this one away
        for (NSArray *f in some) if ([[f objectAtIndex: 1] isEqual: @"tabs"] == tabs) [into addObject: f];
}

// ---- Doing ----

static void use(id v) {
    if (is(v, "NSPopUpButton")) {
        if ([v numberOfItems] < 2) return;
        [v selectItemAtIndex: ([v indexOfSelectedItem] + 1) % [v numberOfItems]];
        [v sendAction: [v action] to: [v target]];
    } else if (is(v, "NSToolbarItem")) {
        [application() sendAction: [v action] to: [v target] from: v];
    } else if (is(v, "NSButton")) {
        [v performClick: nil];
    } else if (is(v, "NSSlider")) {
        [v setDoubleValue: [v doubleValue] < [v maxValue] ? [v maxValue] : [v minValue]];
        [v sendAction: [v action] to: [v target]];
    } else if (is(v, "NSSegmentedControl")) {
        [v setSelectedSegment: ([v selectedSegment] + 1) % ([v segmentCount] ?: 1)];
        [v sendAction: [v action] to: [v target]];
    } else if (is(v, "NSTabView")) {
        NSArray *tabs = [v tabViewItems];
        [v selectTabViewItem: [tabs objectAtIndex: ([tabs indexOfObjectIdenticalTo: [v selectedTabViewItem]] + 1) % [tabs count]]];
    } else if (is(v, "NSTableView")) {
        [v selectRowIndexes: [NSIndexSet indexSetWithIndex: (NSUInteger)(([v selectedRow] + 1) % [v numberOfRows])] byExtendingSelection: NO];
    } else if (is(v, "NSTextField")) {
        [v setStringValue: @"parallax"];
        [v sendAction: [v action] to: [v target]];
    }
}

static void perform(NSArray *f) {
    NSString *kind = [f objectAtIndex: 1], *name = [f objectAtIndex: 2];
    if ([kind isEqual: @"menu"]) {
        if (!menus([application() mainMenu], @"", nil, name, 0)) tell(@"isn't there any more");
        return;
    }
    long number = strtol([[f lastObject] UTF8String], 0, 10);
    for (NSWindow *w in visibleWindows())
        for (id v in thingsIn(w))
            if (usable(v) && [kindOf(v) isEqual: kind] && [placeName(w, v) isEqual: name] && --number == 0) { use(v); return; }
    tell(@"isn't there any more");
}

/// Back to the windows that were there at first: one modal session at a time, so it is called until it says YES.
static BOOL settled(void) {
    NSApplication *app = application();
    BOOL calm = YES;
    if ([app modalWindow]) { NSWindow *w = [app modalWindow]; [app abortModal]; [w orderOut: nil]; return NO; }
    for (NSWindow *w in visibleWindows()) {
        if ([firstWindows containsObject: w]) continue;
        if ([w sheetParent]) [[w sheetParent] endSheet: w];
        [w orderOut: nil];
        calm = NO;
    }
    for (NSWindow *w in firstWindows)
        if (![w isVisible]) { [w makeKeyAndOrderFront: nil]; calm = NO; }
    return calm;
}

// ---- The thread that asks. All of the above runs on the application's first thread, also while a dialog holds it. ----

/// Runs WHAT there and waits. NO: it didn't come back in time; it may still be at work (a modal dialog), and the next one runs inside of it.
static BOOL there(int milliseconds, void (^what)(void)) {
    __block volatile int over = 0;
    void (^kept)(void) = [[^{ void *pool = objc_autoreleasePoolPush(); what(); objc_autoreleasePoolPop(pool); over = 1; } copy] retain]; // lives on: it may end after we stopped waiting
    CFRunLoopPerformBlock(CFRunLoopGetMain(), @[@"kCFRunLoopDefaultMode", @"NSModalPanelRunLoopMode", @"NSEventTrackingRunLoopMode"], kept);
    CFRunLoopWakeUp(CFRunLoopGetMain());
    for (int waited = 0; !over && waited < milliseconds; waited += 5) usleep(5000);
    return over != 0;
}

static NSArray *lookFromHere(void) {
    __block NSArray *seen = nil;
    return there(3000, ^{ seen = [look() retain]; }) ? seen : nil;
}

/// Looks until two looks are the same, for a while
static NSArray *lookWhenCalm(void) {
    NSArray *last = nil;
    for (int i = 0; i < 12; i++) {
        usleep(i ? 120000 : 60000);
        NSArray *now = lookFromHere();
        if (!now) return last;
        if (last && [last isEqual: now]) return now;
        last = now;
    }
    return last;
}

static void backToStart(void) {
    __block BOOL calm = NO;
    for (int i = 0; i < 10 && !calm; i++) {
        if (!there(2000, ^{ calm = settled(); })) return;
        usleep(40000);
    }
}

static void explore(NSMutableArray *todo, NSArray *done, long most) {
    long tried = 0;
    while ([todo count] && tried < most) {
        void *pool = objc_autoreleasePoolPush();
        NSArray *f = [[todo objectAtIndex: 0] retain], *way = [f objectAtIndex: 0];
        NSString *name = [called(f) retain];
        [todo removeObjectAtIndex: 0];
        BOOL again = [done containsObject: [@"+" stringByAppendingString: name]]; // it opened a window whose controls aren't all tried
        if (again || ![done containsObject: name]) {
            backToStart();
            if (!again) answer(@"begin", quoted(name), nil);
            for (NSArray *step in way) { there(1500, ^{ perform(step); }); lookWhenCalm(); }
            NSArray *before = lookWhenCalm();
            __block NSArray *windowsBefore = nil;
            there(3000, ^{ windowsBefore = [visibleWindows() retain]; [effects removeAllObjects]; exploring = YES; });
            BOOL back = there(1500, ^{ perform(f); });
            NSArray *after = lookWhenCalm();
            NSMutableArray *said = [NSMutableArray array];
            __block NSArray *told = nil;
            there(3000, ^{ exploring = NO; told = [effects copy]; });
            for (NSString *e in told) if (![said containsObject: e]) [said addObject: e];
            for (NSString *s in after) if (![before containsObject: s]) [said addObject: [@"shows " stringByAppendingString: s]];
            for (NSString *s in before) if (after && ![after containsObject: s]) [said addObject: [@"no longer shows " stringByAppendingString: s]];
            if (after && !back) [said addObject: @"waits for an answer"]; // a modal dialog
            NSMutableArray *quotedEffects = [NSMutableArray array];
            for (NSString *s in said) if ([quotedEffects count] < 40) [quotedEffects addObject: quoted(s)];
            if (!again) answer(@"did", quoted(name), [NSString stringWithFormat: @", \"effects\": [%@]", [quotedEffects componentsJoinedByString: @", "]]), tried++;
            if (!after) { answer(@"stuck", quoted(name), nil); return; } // whoever reads this starts the application again
            if ([way count] + 1 < DEEPEST)
                there(3000, ^{
                    NSMutableArray *opened = [NSMutableArray array];
                    for (NSWindow *w in visibleWindows()) if (![windowsBefore containsObject: w]) [opened addObject: w];
                    controls(opened, [way arrayByAddingObject: f], todo);
                });
        }
        objc_autoreleasePoolPop(pool);
    }
    if ([todo count]) answer(@"left out", quoted([NSString stringWithFormat: @"%lu more functions", [todo count]]), @", \"why\": \"PARALLAX_MOST\"");
    backToStart();
    answer(@"finished", [NSString stringWithFormat: @"%ld", tried], nil);
}

static long number(const char *name, long otherwise) { const char *s = getenv(name); return s && *s ? strtol(s, 0, 10) : otherwise; }

static void *begin(void *unused) {
    void *pool = objc_autoreleasePoolPush();
    long wait = number("PARALLAX_WAIT", 3000), most = number("PARALLAX_MOST", 200);
    while (![application() isRunning]) usleep(50000);
    there(60000, ^{
        replace("NSWorkspace", "openURL:", (IMP)outside1);
        replace("NSWorkspace", "openFile:", (IMP)outside1);
        replace("NSWorkspace", "launchApplication:", (IMP)outside1);
        replace("NSWorkspace", "openFile:withApplication:", (IMP)outside2);
        replace("NSWorkspace", "openURL:configuration:completionHandler:", (IMP)outsideLater);
        replace("NSWorkspace", "openApplicationAtURL:configuration:completionHandler:", (IMP)outsideLater);
        replace("NSApplication", "terminate:", (IMP)quits);
        Method m = class_getInstanceMethod(objc_getClass("NSApplication"), sel_registerName("reportException:"));
        reported = method_getImplementation(m);
        method_setImplementation(m, (IMP)reports);
    });
    answer(@"ready", quoted([NSString stringWithUTF8String: class_getName([application() class])]), nil);
    usleep((unsigned)wait * 1000);
    NSArray *first = lookWhenCalm(), *done = nil;
    NSMutableArray *lines = [NSMutableArray array];
    for (NSString *s in first) if ([lines count] < 60) [lines addObject: quoted(s)];
    answer(@"starts with", [NSString stringWithFormat: @"[%@]", [lines componentsJoinedByString: @", "]], nil);
    if (getenv("PARALLAX_DONE")) done = [[NSString stringWithContentsOfFile: [NSString stringWithUTF8String: getenv("PARALLAX_DONE")] encoding: 4 error: 0] componentsSeparatedByString: @"\n"];
    NSMutableArray *todo = [[NSMutableArray alloc] init];
    BOOL listed = there(20000, ^{
        firstWindows = [visibleWindows() retain];
        controls(firstWindows, @[], todo);
        menus([application() mainMenu], @"", todo, nil, 0);
    });
    if (listed) explore(todo, done ?: @[], most);
    else answer(@"stuck", quoted(@"the application no longer answers"), nil);
    objc_autoreleasePoolPop(pool);
    return 0;
}

__attribute__((constructor)) static void start(void) {
    const char *file = getenv("PARALLAX_ANSWERS");
    if (!file) return;
    unsetenv("DYLD_INSERT_LIBRARIES"); // only this program, none that it starts
    answers = open(file, 0x1 | 0x8 | 0x200, 0644); // O_WRONLY | O_APPEND | O_CREAT
    if (answers < 0) return;
    put("{\"loaded\": \"explorer\"}\n");
    void *pool = objc_autoreleasePoolPush();
    effects = [[NSMutableArray alloc] init];
    struct sigaction s = {fault, 0, 0x40 | 0x4}; // SA_SIGINFO | SA_RESETHAND
    static const int numbers[] = {4, 5, 6, 8, 10, 11};
    for (unsigned i = 0; i < sizeof(numbers) / sizeof(*numbers); i++) sigaction(numbers[i], &s, 0);
    if (getenv("PARALLAX_BREAK")) damage(getenv("PARALLAX_BREAK"));
    pthread_t thread;
    pthread_create(&thread, 0, begin, 0);
    objc_autoreleasePoolPop(pool);
}

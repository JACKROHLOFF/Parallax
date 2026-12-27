// explore.h: part of witness.m. Tries every function of an app once, from inside, and writes down what each one did, in words that can be held against the same app on another system: which window came with what in it,
// what was added, removed, switched, typed, saved as a setting, copied, opened outside. It knows no app. The driver asks "explore FILE" (JSON in the witness's folder):
//   {"leave": regex, "leave name": regex, "most": N, "seconds": S, "done": [functions not to try again], "only": [functions to try and nothing else]}
// and reads explored.jsonl there: a line {"begin": FUNCTION} before each one (the app may end in it) and one with all about it after; at the end {"end": …}.
// A function's name is the way to it: "window 'Find' > button 'Next' [next:]", "menu Edit > Find > Find… [performFindPanelAction:] / window … > …" for what a step before has to open first.
// Clicks and keys are events in the app's own queue, so a control is hit, tracks and answers as under a hand, but nothing has to be waited for longer than it takes: some 150 ms for a function.
// What would leave the app (web pages, other programs, the end of the app itself) is told and not done, on every system alike.

static void onFirstThread(void (^what)(void));
static FILE *explored;
static NSMutableArray *outside;      // what the app wanted from outside since the last look
static NSMenu *openMenu;             // the menu that lies open now
static id openPopover;
static NSMutableArray *held;         // looks and the views in them: let go on the first thread, never on this one
static pthread_t firstThread;
static NSRegularExpression *leaveAction, *leaveName;
static NSMutableSet *doneAlready, *seenThings, *onlyThese, *road; static BOOL roadOnly;  // the road: what the same tester did in this app on a genuine macOS
static double exploreEnd; static NSInteger exploreLeft; static BOOL byHand;  // "by hand": also what only a hand and a keyboard do, see below

static void tell(NSString *what) { if (outside && what) @synchronized (outside) { if (outside.count < 40) [outside addObject:what]; } }
static NSString *shorter(NSString *s, NSUInteger most) { s = [[s componentsSeparatedByCharactersInSet:[NSCharacterSet newlineCharacterSet]] componentsJoinedByString:@" "]; return s.length > most ? [s substringToIndex:[s rangeOfComposedCharacterSequenceAtIndex:most].location] : s; }

// ---- what would leave the app ----

static NSString *named(id o) { if ([o isKindOfClass:[NSArray class]]) { NSMutableArray *a = [NSMutableArray array]; for (id x in o) [a addObject:named(x)]; return [a componentsJoinedByString:@", "]; } return shorter([o isKindOfClass:[NSURL class]] ? [o absoluteString] : [o description] ?: @"nothing", 200); }
static BOOL opens1(id self, SEL _cmd, id a) { tell([@"opens " stringByAppendingString:named(a)]); return YES; }
static BOOL opens2(id self, SEL _cmd, id a, id b) { return opens1(self, _cmd, a); }
static BOOL opens3(id self, SEL _cmd, id a, id b, id c) { return opens1(self, _cmd, a); }
static BOOL opens5(id self, SEL _cmd, id a, id b, NSUInteger c, id d, id *e) { return opens1(self, _cmd, a); }
static id opensE(id self, SEL _cmd, id a, NSUInteger b, id c, NSError **e) { tell([@"opens " stringByAppendingString:named(a)]); if (e) *e = nil; return [NSClassFromString(@"NSRunningApplication") performSelector:@selector(currentApplication)]; }
static void opensThen(id self, SEL _cmd, id a, id b, void (^then)(id, NSError *)) { tell([@"opens " stringByAppendingString:named(a)]); if (then) then([NSClassFromString(@"NSRunningApplication") performSelector:@selector(currentApplication)], nil); }
static void opensWith(id self, SEL _cmd, id a, id with, id b, void (^then)(id, NSError *)) { opensThen(self, _cmd, a, b, then); }
static void shows(id self, SEL _cmd, id a) { tell([@"shows in the Finder " stringByAppendingString:named(a)]); }
static BOOL showsIn(id self, SEL _cmd, id a, id b) { tell([@"shows in the Finder " stringByAppendingString:named(a ?: b)]); return YES; }
static void quits(id self, SEL _cmd, id sender) { tell(@"quits"); }

static struct { Method m; IMP was; } replaced[24]; static int replacedCount;
static void instead(const char *class, const char *selector, IMP with) {
    Method m = class_getInstanceMethod(objc_getClass(class), sel_registerName(selector));
    if (m && replacedCount < 24) { replaced[replacedCount].m = m; replaced[replacedCount++].was = method_setImplementation(m, with); }
}
static void goOutside(void) { while (replacedCount) { replacedCount--; method_setImplementation(replaced[replacedCount].m, replaced[replacedCount].was); } }

static void stayInside(void) {
    if (!outside) outside = [NSMutableArray new]; if (!held) held = [NSMutableArray new];
    const char *w = object_getClassName([NSClassFromString(@"NSWorkspace") performSelector:@selector(sharedWorkspace)]) ?: "NSWorkspace";  // Darling's is a class below it
    instead(w, "openURL:", (IMP)opens1); instead(w, "openFile:", (IMP)opens1); instead(w, "openFile:withApplication:", (IMP)opens2); instead(w, "openFile:withApplication:andDeactivate:", (IMP)opens3); instead(w, "launchApplication:", (IMP)opens1);
    instead(w, "openURL:options:configuration:error:", (IMP)opensE); instead(w, "launchApplicationAtURL:options:configuration:error:", (IMP)opensE); instead(w, "openURLs:withAppBundleIdentifier:options:additionalEventParamDescriptor:launchIdentifiers:", (IMP)opens5);
    instead(w, "openURL:configuration:completionHandler:", (IMP)opensThen); instead(w, "openApplicationAtURL:configuration:completionHandler:", (IMP)opensThen); instead(w, "openURLs:withApplicationAtURL:configuration:completionHandler:", (IMP)opensWith);
    instead(w, "activateFileViewerSelectingURLs:", (IMP)shows); instead(w, "selectFile:inFileViewerRootedAtPath:", (IMP)showsIn);
    instead("NSApplication", "terminate:", (IMP)quits);
    static BOOL once; if (once) return; once = YES;
    [[NSNotificationCenter defaultCenter] addObserverForName:@"NSMenuDidBeginTrackingNotification" object:nil queue:nil usingBlock:^(NSNotification *n) { [openMenu release]; openMenu = [n.object retain]; }];
    [[NSNotificationCenter defaultCenter] addObserverForName:@"NSPopoverDidShowNotification" object:nil queue:nil usingBlock:^(NSNotification *n) { [openPopover release]; openPopover = [n.object retain]; }];
    // Nothing waits for a picture to have moved.
    NSMutableDictionary *said = [[[NSUserDefaults standardUserDefaults] volatileDomainForName:NSArgumentDomain] mutableCopy] ?: [NSMutableDictionary new];
    [said addEntriesFromDictionary:@{@"NSAutomaticWindowAnimationsEnabled": @NO, @"NSWindowResizeTime": @0.001, @"NSToolbarFullScreenAnimationDuration": @0}];
    [[NSUserDefaults standardUserDefaults] setVolatileDomain:said forName:NSArgumentDomain];
}

// ---- a look at everything ----

// Each thing with the object itself, which serves inside only: the same view before and after is the same thing even when all that is to be read in it has changed.
static NSString *nameOf(NSView *v, NSString *text) {
    NSString *s = text.length ? text : nil;
    @try {
        if (!s && [v respondsToSelector:@selector(accessibilityLabel)]) s = some([(id)v accessibilityLabel]);
        if (!s.length && [v respondsToSelector:@selector(toolTip)]) s = some([v toolTip]);
        if (!s.length && is(v, "NSButton")) s = some([[(NSButton *)v image] name]);
        if (!s.length && is(v, "NSTextField")) s = some([(NSTextField *)v placeholderString]);
    } @catch (NSException *e) { }
    return shorter(s ?: @"", 60);
}

static BOOL inside(NSView *v, const char *part) { for (; v; v = [v superview]) if (strstr(object_getClassName(v), part)) return YES; return NO; }

static NSMutableDictionary *thing(NSView *v, NSString *kind, NSString *text) { return [NSMutableDictionary dictionaryWithObjectsAndKeys:kind, @"kind", text ?: @"", @"text", v, @"view", nil]; }

static void things(NSView *v, NSMutableArray *out, int depth) {
    if (depth > 60 || out.count > 500 || [v isHidden] || [v alphaValue] < 0.05 || (depth && strstr(object_getClassName(v), "Toolbar"))) return;  // a toolbar's items are asked by themselves
    NSRect seen = NSIntersectionRect([v visibleRect], [v bounds]); NSMutableDictionary *d = nil; BOOL inner = YES;  // since macOS 14 what is visible of a view that doesn't clip may lie outside of it
    if (seen.size.width >= 1 && seen.size.height >= 1) @try {
        const char *name = object_getClassName(v);
        if (strstr(name, "ThemeWidget") || strstr(name, "ThemeCloseWidget") || strstr(name, "ThemeZoomWidget") || strstr(name, "Titlebar")) inner = strstr(name, "Titlebar") != NULL;  // the window's own
        else if (is(v, "NSTextView")) { NSTextView *t = (id)v; if (![t isFieldEditor]) { d = thing(v, [t isEditable] ? @"editor" : @"text", some([t string])); d[@"value"] = @([[t string] length]); } inner = NO; }
        else if (is(v, "NSTextField")) { NSTextField *t = (id)v; d = thing(v, [t isEditable] ? @"field" : @"text", is(t, "NSSecureTextField") ? @"" : some([t stringValue])); inner = NO; }
        else if (is(v, "NSPopUpButton")) { NSPopUpButton *p = (id)v; d = thing(v, @"choice", some([p titleOfSelectedItem])); d[@"items"] = [p itemTitles] ?: @[]; d[@"value"] = @([p indexOfSelectedItem]); inner = NO; }
        else if (is(v, "NSButton")) {
            NSButton *b = (id)v; d = thing(v, @"button", [b imagePosition] == NSImageOnly ? @"" : some([b title])); if ([[b cell] showsStateBy]) d[@"value"] = @([b state]); inner = NO;
            if ([b action]) d[@"action"] = @(sel_getName([b action]));
        } else if (is(v, "NSSegmentedControl")) {
            NSSegmentedControl *s = (id)v; NSMutableArray *a = [NSMutableArray array]; for (NSInteger i = 0; i < [s segmentCount]; i++) [a addObject:some([s labelForSegment:i]) ?: @""];
            d = thing(v, @"segments", [a componentsJoinedByString:@"|"]); d[@"items"] = a; d[@"value"] = @([s selectedSegment]); inner = NO;
        } else if (is(v, "NSTableView")) { NSTableView *t = (id)v; d = thing(v, is(v, "NSOutlineView") ? @"outline" : @"table", @""); d[@"rows"] = @([t numberOfRows]); d[@"value"] = @([t selectedRow]); }
        else if (is(v, "NSCollectionView")) { NSCollectionView *t = (id)v; d = thing(v, @"collection", @""); d[@"value"] = [t selectionIndexPaths].count ? @1 : @0; }
        else if (is(v, "NSTabView")) { NSTabView *t = (id)v; NSMutableArray *a = [NSMutableArray array]; for (NSTabViewItem *i in [t tabViewItems]) [a addObject:some([i label]) ?: @""]; d = thing(v, @"tabs", some([[t selectedTabViewItem] label])); d[@"items"] = a; }
        else if (is(v, "NSImageView")) { d = thing(v, @"picture", @""); d[@"value"] = @([(NSImageView *)v image] != nil); inner = NO; }
        else if (is(v, "NSProgressIndicator")) d = thing(v, @"progress", @"");
        else if (is(v, "NSSwitch")) { d = thing(v, @"switch", @""); d[@"value"] = @([(NSControl *)v integerValue]); inner = NO; }
        else if (is(v, "NSSlider") || is(v, "NSStepper") || is(v, "NSColorWell") || is(v, "NSDatePicker") || is(v, "NSLevelIndicator")) {
            d = thing(v, is(v, "NSSlider") ? @"slider" : is(v, "NSStepper") ? @"stepper" : is(v, "NSColorWell") ? @"colour" : is(v, "NSDatePicker") ? @"date" : @"level", @"");
            if (is(v, "NSSlider") || is(v, "NSStepper") || is(v, "NSLevelIndicator")) d[@"value"] = @([(NSControl *)v doubleValue]);
            inner = NO;
        } else if (is(v, "NSControl")) d = thing(v, @"control", @"");
        else if (![[v subviews] count]) d = thing(v, @"view", @"");
        if (d) {
            d[@"class"] = @(name); d[@"name"] = nameOf(v, d[@"text"]); if (is(v, "NSControl")) d[@"on"] = @([(NSControl *)v isEnabled]);
            if (is(v, "NSControl") && !d[@"action"] && [(NSControl *)v action]) d[@"action"] = @(sel_getName([(NSControl *)v action]));
            NSRect r = [v convertRect:seen toView:nil]; NSSize all = [[v window] frame].size;
            d[@"in window"] = [NSValue valueWithRect:r]; d[@"at"] = @[@(round(r.origin.x)), @(round(all.height - NSMaxY(r))), @(round(r.size.width)), @(round(r.size.height))];
            [out addObject:d];
        }
        if (strstr(name, "HostingView") || strstr(name, "WebView") || (![[v subviews] count] && ![d[@"text"] length] && !is(v, "NSControl"))) {
            NSMutableArray *drawn = [NSMutableArray array]; accessible(v, drawn, 0); NSRect frame = [[v window] frame]; CGFloat top = NSMaxY([[[objc_getClass("NSScreen") screens] firstObject] frame]);
            for (NSDictionary *a in drawn) {  // only what can be read or pressed; groups say nothing
                NSString *role = a[@"kind"], *kind = [role isEqual:@"text"] ? @"text" : [role hasPrefix:@"AX"] ? [[role substringFromIndex:2] lowercaseString] : nil; NSArray *p = a[@"at"];
                if (!kind || [@[@"group", @"scrollarea", @"unknown", @"scrollbar", @"splitter", @"layoutarea"] containsObject:kind] || [p[2] intValue] < 2 || [p[3] intValue] < 2) continue;
                NSMutableDictionary *t = thing(v, kind, a[@"text"]); t[@"class"] = a[@"class"]; t[@"name"] = shorter(a[@"text"], 60); t[@"drawn"] = @YES;
                NSRect r = NSMakeRect([p[0] doubleValue] - frame.origin.x, top - [p[1] doubleValue] - [p[3] doubleValue] - frame.origin.y, [p[2] doubleValue], [p[3] doubleValue]);
                t[@"in window"] = [NSValue valueWithRect:r]; t[@"at"] = @[@(round(r.origin.x)), @(round(frame.size.height - NSMaxY(r))), p[2], p[3]];
                [out addObject:t];
            }
        }
    } @catch (NSException *e) { }
    if (inner) for (NSView *c in [[v subviews] copy]) things(c, out, depth + 1);
}

static BOOL mine(NSWindow *w) { const char *n = object_getClassName(w); return [w isVisible] && !strstr(n, "StatusBar") && !strstr(n, "MenuWindow") && !strstr(n, "GlassEffect") && !strstr(n, "FullScreenWindow") && !strstr(n, "ToolTip") && [w frame].size.width > 8; }

// synchronize first: a Darling without parallel/repairs' "one domain under two names" shows only then what was set, and macOS answers the same with or without it.
static NSDictionary *settingsNow(void) { NSString *name = [[NSBundle mainBundle] bundleIdentifier]; [[NSUserDefaults standardUserDefaults] synchronize]; return (name ? [[NSUserDefaults standardUserDefaults] persistentDomainForName:name] : nil) ?: @{}; }

// Can this recorder see that a setting is kept? It keeps one of its own, looks and takes it away. "yes"; "no": it lies in the file and the recorder doesn't see it, so nothing can be said about any setting; "nothing is kept": not in the file either.
static NSString *settingsSeen(void) {
    NSString *name = [[NSBundle mainBundle] bundleIdentifier], *k = @"witness looks"; if (!name) return @"no"; NSUserDefaults *u = [NSUserDefaults standardUserDefaults];
    [u setObject:@"a" forKey:k]; BOOL one = [settingsNow()[k] isEqual:@"a"]; [u setObject:@"b" forKey:k]; BOOL two = [settingsNow()[k] isEqual:@"b"];
    BOOL file = [[NSDictionary dictionaryWithContentsOfFile:[NSHomeDirectory() stringByAppendingFormat:@"/Library/Preferences/%@.plist", name]][k] isEqual:@"b"];
    [u removeObjectForKey:k]; BOOL gone = !settingsNow()[k]; return one && two && gone ? @"yes" : file ? @"no" : @"nothing is kept";
}

static NSMutableDictionary *lookAt(NSWindow *w) {
    NSMutableArray *in = [NSMutableArray array]; things([[w contentView] superview] ?: [w contentView], in, 0);
    NSMutableDictionary *d = [NSMutableDictionary dictionaryWithObjectsAndKeys:w, @"window", in, @"in", some([w title]) ?: @"", @"title", @(object_getClassName(w)), @"class", @([w isKeyWindow]), @"key", nil];
    // The content's size: a title bar is 28 or 32 points high on macOS, and in Darling lies outside of the window's frame.
    NSSize all = [w frame].size, in_ = [w contentView] ? [[w contentView] frame].size : all; d[@"size"] = @[@(round(in_.width)), @(round(in_.height))]; d[@"frame"] = @[@(all.width), @(all.height)]; d[@"small"] = @([w isMiniaturized]); d[@"full"] = @(([w styleMask] & NSWindowStyleMaskFullScreen) != 0);
    NSMutableArray *bar = [NSMutableArray array];
    for (NSToolbarItem *i in [[w toolbar] isVisible] ? [[w toolbar] visibleItems] : nil) {
        NSString *id_ = [i itemIdentifier]; if ([id_ hasPrefix:@"NSToolbar"] && ([id_ rangeOfString:@"Space"].length || [id_ rangeOfString:@"Separator"].length)) continue;
        if ([i view]) { NSUInteger had = bar.count; things([i view], bar, 0); if (bar.count > had) continue; }
        [bar addObject:[NSMutableDictionary dictionaryWithObjectsAndKeys:@"tool", @"kind", shorter([some([i label]) length] ? some([i label]) : some([i toolTip]) ?: id_ ?: @"", 60), @"text", i, @"view", @([i isEnabled]), @"on", [i action] ? @(sel_getName([i action])) : @"", @"action", nil]];
    }
    d[@"bar"] = bar; return d;
}

static NSMutableDictionary *lookAll(void) {
    NSMutableArray *windows = [NSMutableArray array], *menus = [NSMutableArray array];
    for (NSWindow *w in [[NSApp windows] copy]) if (mine(w)) [windows addObject:lookAt(w)];
    list([NSApp mainMenu], @"", @"", menus); NSArray *items = statusItems(); for (NSUInteger i = 0; i < items.count; i++) list(statusMenu(items[i]), [NSString stringWithFormat:@"s%lu", i], @"status item", menus);
    NSUndoManager *undo = [[[NSApp keyWindow] firstResponder] undoManager]; id first = [[NSApp keyWindow] firstResponder];
    return [NSMutableDictionary dictionaryWithObjectsAndKeys:windows, @"windows", menus, @"menus", settingsNow(), @"settings", [undo canUndo] ? some([undo undoActionName]) ?: @"" : @"-", @"undo", @([[objc_getClass("NSPasteboard") generalPasteboard] changeCount]), @"copies",
        first ? @(object_getClassName(first)) : @"none", @"focus", @([NSApp modalWindow] != nil), @"modal", @(exceptions), @"exceptions", nil];
}

// ---- what changed ----

static NSString *plainName(NSString *class) {  // as the source has it: not what observing or a private module makes of it
    for (NSString *p in @[@"..NSKVONotifying_", @"NSKVONotifying_", @"."]) while ([class hasPrefix:p]) class = [class substringFromIndex:p.length];
    return class;
}

static NSString *shown(NSDictionary *t) { return [NSString stringWithFormat:@"%@ '%@'%@", t[@"kind"], shorter([t[@"text"] length] ? t[@"text"] : t[@"name"], 80), t[@"on"] && ![t[@"on"] boolValue] ? @" off" : @""]; }
static BOOL telling(NSDictionary *t) { return ![@[@"view", @"control", @"progress"] containsObject:t[@"kind"]] && !([t[@"kind"] isEqual:@"picture"] && ![t[@"name"] length]); }

static NSArray *contents(NSDictionary *w) {
    NSMutableArray *out = [NSMutableArray array]; NSUInteger rest = 0;
    for (NSDictionary *t in w[@"bar"]) if (telling(t)) [out addObject:shown(t)];
    for (NSDictionary *t in w[@"in"]) if (telling(t)) { if (out.count < 60) [out addObject:shown(t)]; } else rest++;
    if (rest && !out.count) [out addObject:[NSString stringWithFormat:@"%lu views", rest]];
    return out;
}

static NSArray *difference(NSDictionary *a, NSDictionary *b) {
    NSMutableArray *out = [NSMutableArray array];
    #define DID(...) do { if (out.count < 70) [out addObject:@[__VA_ARGS__]]; } while (0)
    NSMutableDictionary *was = [NSMutableDictionary dictionary]; for (NSDictionary *w in a[@"windows"]) was[[NSValue valueWithPointer:w[@"window"]]] = w;
    for (NSDictionary *w in b[@"windows"]) {
        NSValue *key = [NSValue valueWithPointer:w[@"window"]]; NSDictionary *o = was[key]; NSString *title = w[@"title"];
        if (!o) { DID(@"window comes", title, plainName(w[@"class"]), w[@"size"], contents(w)); continue; }
        [was removeObjectForKey:key];
        if (![o[@"title"] isEqual:title]) DID(@"title", o[@"title"], title);
        if (![o[@"size"] isEqual:w[@"size"]]) DID(@"size", title, w[@"size"]);
        if (![o[@"key"] isEqual:w[@"key"]] && [w[@"key"] boolValue]) DID(@"in front", title);
        for (NSString *k in @[@"small", @"full"]) if (![o[k] isEqual:w[k]]) DID(k, title, w[k]);
        NSMutableDictionary *had = [NSMutableDictionary dictionary]; NSCountedSet *drawn = [NSCountedSet set];
        for (NSDictionary *t in [o[@"in"] arrayByAddingObjectsFromArray:o[@"bar"]]) if (t[@"drawn"]) [drawn addObject:shown(t)]; else had[[NSValue valueWithPointer:t[@"view"]]] = t;
        for (NSDictionary *t in [w[@"in"] arrayByAddingObjectsFromArray:w[@"bar"]]) {
            if (t[@"drawn"]) { NSString *s = shown(t); if ([drawn containsObject:s]) [drawn removeObject:s]; else DID(@"+", s); continue; }
            NSValue *me = [NSValue valueWithPointer:t[@"view"]]; NSDictionary *before = had[me];
            if (!before) { if (telling(t)) DID(@"+", shown(t)); continue; }
            NSString *what = [NSString stringWithFormat:@"%@ '%@'", t[@"kind"], shorter([before[@"name"] length] ? before[@"name"] : before[@"text"], 60)];
            if (![before[@"text"] isEqual:t[@"text"]]) DID(@"text", what, shorter(t[@"text"], 120));
            for (NSString *k in @[@"on", @"value", @"rows"]) if (t[k] && ![before[k] isEqual:t[k]]) DID(k, what, t[k]);
            [had removeObjectForKey:me];
        }
        for (NSValue *t in had) if (telling(had[t])) DID(@"-", shown(had[t]));
        for (NSString *s in drawn) DID(@"-", s);
    }
    for (NSValue *key in was) DID(@"window goes", was[key][@"title"], plainName(was[key][@"class"]));
    NSMutableDictionary *had = [NSMutableDictionary dictionary]; for (NSDictionary *m in a[@"menus"]) had[m[@"path"]] = m;
    for (NSDictionary *m in b[@"menus"]) {
        NSDictionary *o = had[m[@"path"]];
        if (!o) { DID(@"menu +", m[@"name"]); continue; }
        [had removeObjectForKey:m[@"path"]];
        if (![o[@"name"] isEqual:m[@"name"]]) DID(@"menu says", o[@"name"], m[@"name"]);
        else if (![o[@"mark"] isEqual:m[@"mark"]]) DID(@"mark", m[@"name"], m[@"mark"]);
        else if (![o[@"on"] isEqual:m[@"on"]]) DID([m[@"on"] boolValue] ? @"menu on" : @"menu off", m[@"name"]);
    }
    for (NSString *k in had) DID(@"menu -", had[k][@"name"]);
    NSDictionary *s1 = a[@"settings"], *s2 = b[@"settings"];
    for (NSString *k in s2) if (![s2[k] isEqual:s1[k]]) DID(@"setting", k, shorter([s2[k] description], 80));
    for (NSString *k in s1) if (!s2[k]) DID(@"setting gone", k);
    if (![a[@"undo"] isEqual:b[@"undo"]]) DID(@"undo", b[@"undo"]);
    if (![a[@"copies"] isEqual:b[@"copies"]]) DID(@"copied", shorter(some([[objc_getClass("NSPasteboard") generalPasteboard] stringForType:@"public.utf8-plain-text"]) ?: [[[objc_getClass("NSPasteboard") generalPasteboard] types] componentsJoinedByString:@" "] ?: @"", 100));
    if (![a[@"focus"] isEqual:b[@"focus"]]) DID(@"focus", plainName(b[@"focus"]));
    if (![a[@"modal"] isEqual:b[@"modal"]]) DID(@"modal", b[@"modal"]);
    if (![a[@"exceptions"] isEqual:b[@"exceptions"]]) DID(@"exception", b[@"exceptions"]);
    @synchronized (outside) { for (NSString *o in outside) DID(@"outside", o); [outside removeAllObjects]; }
    if (openMenu) { NSMutableArray *names = [NSMutableArray array]; for (NSMenuItem *i in [openMenu itemArray]) if (![i isSeparatorItem] && ![i isHidden]) [names addObject:shorter(some([i title]) ?: @"", 60)]; DID(@"menu opens", names); }
    return out;
}

// ---- waiting for the first thread, and saying where it hangs ----

static void *heldAt[64]; static volatile int heldDepth;
static void whereNow(int number) { heldDepth = backtrace(heldAt, 64); }

static NSString *heldBy(void) {
    heldDepth = 0; pthread_kill(firstThread, SIGUSR2); for (int i = 0; i < 100 && !heldDepth; i++) usleep(5000);
    NSMutableArray *names = [NSMutableArray array];
    for (int i = 2; i < heldDepth && names.count < 24; i++) { char text[400]; place_(text, sizeof text, (uintptr_t)heldAt[i]); [names addObject:@(text)]; }
    return [names componentsJoinedByString:@" < "];
}

static BOOL onFirst(double seconds, void (^what)(void)) {  // YES: done in time. The block may still run later.
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    onFirstThread([^{ @try { what(); } @catch (NSException *e) { SAY("exception %s: %s", e.name.UTF8String, e.reason.UTF8String); exceptions++; } dispatch_semaphore_signal(done); } copy]);
    return dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, (int64_t)(seconds * NSEC_PER_SEC))) == 0;
}

static NSUInteger quick(void) {  // a cheap number that changes when the windows or their words do
    __block NSUInteger sum = 5381;
    @autoreleasepool {
        for (NSWindow *w in [NSApp windows]) if (mine(w)) {
            sum = sum * 33 + (NSUInteger)w; sum = sum * 33 + [[w title] hash]; sum = sum * 33 + (NSUInteger)([w frame].size.width * 7 + [w frame].size.height); sum = sum * 33 + [w isKeyWindow];
            NSMutableArray *in = [NSMutableArray array]; things([[w contentView] superview] ?: [w contentView], in, 0);
            for (NSDictionary *t in in) sum = sum * 33 + (NSUInteger)t[@"view"] + [t[@"text"] hash] + [t[@"value"] hash];
        }
        sum = sum * 33 + (NSUInteger)[[NSApp keyWindow] firstResponder] + (NSUInteger)openMenu + (NSUInteger)[NSApp modalWindow];
    }
    return sum;
}

static NSString *quiet(double least, double most) {  // waits until nothing changes any more; nil, or where the first thread hangs
    double begin = CFAbsoluteTimeGetCurrent(); __block NSUInteger last = 0; int same = 0;
    usleep(least * 1e6);
    while (CFAbsoluteTimeGetCurrent() - begin < most) {
        __block NSUInteger now = 0; __block BOOL waits = NO;  // clicks and keys that nobody has fetched yet
        if (!onFirst(4, ^{ now = quick(); waits = [NSApp nextEventMatchingMask:NSEventMaskLeftMouseDown | NSEventMaskLeftMouseUp | NSEventMaskKeyDown untilDate:[NSDate distantPast] inMode:NSDefaultRunLoopMode dequeue:NO] != nil; })) {
            if (!onFirst(2, ^{})) return heldBy();
            same = 0; continue;  // asking for events let the app go on, and it opened an alert inside the question: it waits for an answer, and doesn't hang
        }
        same = now == last && !waits ? same + 1 : 0; last = now; if (same >= 2) return nil;
        usleep(35000);
    }
    return nil;
}

// ---- doing it ----

static void postMouse(NSWindow *w, NSPoint p, NSInteger count, BOOL right) {
    static NSInteger number = 7000; number++;
    for (int up = 0; up < 2; up++)
        [NSApp postEvent:[NSEvent mouseEventWithType:right ? up ? NSEventTypeRightMouseUp : NSEventTypeRightMouseDown : up ? NSEventTypeLeftMouseUp : NSEventTypeLeftMouseDown location:p modifierFlags:0 timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil
                                                 eventNumber:number clickCount:count pressure:up ? 0 : 1] atStart:NO];
}

static void postKeys(NSWindow *w, NSString *text) {
    for (NSUInteger i = 0; i < text.length; i++) for (int up = 0; up < 2; up++)
        [NSApp postEvent:[NSEvent keyEventWithType:up ? NSEventTypeKeyUp : NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil characters:[text substringWithRange:NSMakeRange(i, 1)]
                                     charactersIgnoringModifiers:[text substringWithRange:NSMakeRange(i, 1)] isARepeat:NO keyCode:[@"asdfhgzxcv.bqweryt123465=97-80]ou[ip.lj'k;\\,/nm" rangeOfString:[text substringWithRange:NSMakeRange(i, 1)]].location & 0x7f] atStart:NO];
}

static NSPoint middle(NSDictionary *t) { NSRect r = [t[@"in window"] rectValue]; return NSMakePoint(NSMidX(r), NSMidY(r)); }

// ---- by hand ("by hand": true in the request) ----
// Keys with meaning, held modifiers and the wheel, and what is selected or typed afterwards, told in words. The events are given to the app at once and not through its queue, so that each has been dealt with when the next one comes and the
// state can be read between them. Off unless asked for: recordings made before don't have these functions.

static void keyNow(NSWindow *w, unichar c, unsigned short code, NSUInteger flags) {
    NSString *s = [NSString stringWithCharacters:&c length:1]; if (c >= 0xF700) flags |= NSEventModifierFlagFunction;
    for (int up = 0; up < 2; up++) [NSApp sendEvent:[NSEvent keyEventWithType:up ? NSEventTypeKeyUp : NSEventTypeKeyDown location:NSZeroPoint modifierFlags:flags timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil
                                                                   characters:s charactersIgnoringModifiers:s isARepeat:NO keyCode:code]];
}

static void clickNow(NSWindow *w, NSPoint p, NSUInteger flags) {  // the release waits in the queue: the press tracks until it finds it
    NSEvent *e[2]; for (int up = 0; up < 2; up++) e[up] = [NSEvent mouseEventWithType:up ? NSEventTypeLeftMouseUp : NSEventTypeLeftMouseDown location:p modifierFlags:flags timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil eventNumber:6999 clickCount:1 pressure:up ? 0 : 1];
    [NSApp postEvent:e[1] atStart:YES]; [NSApp sendEvent:e[0]];
    NSEvent *left = [NSApp nextEventMatchingMask:NSEventMaskLeftMouseUp untilDate:[NSDate distantPast] inMode:NSDefaultRunLoopMode dequeue:YES]; if (left) [NSApp sendEvent:left];
}

static NSString *rowsOf(NSTableView *t) { NSMutableArray *a = [NSMutableArray array]; NSIndexSet *s = [t selectedRowIndexes]; for (NSUInteger i = [s firstIndex]; i != NSNotFound && a.count < 9; i = [s indexGreaterThanIndex:i]) [a addObject:@(i)]; return a.count ? [a componentsJoinedByString:@"+"] : @"none"; }

static NSPoint rowAt(NSTableView *t, NSInteger row) { NSRect r = [t convertRect:NSIntersectionRect([t rectOfRow:row], [t visibleRect]) toView:nil]; return NSMakePoint(NSMinX(r) + MIN(r.size.width / 2, 90), NSMidY(r)); }

static void rowsByHand(NSWindow *w, NSTableView *t) {
    if ([t numberOfRows] < 3 || NSIsEmptyRect(NSIntersectionRect([t rectOfRow:2], [t visibleRect]))) { tell(@"by hand: fewer than three rows to be seen"); return; }
    NSString *many = [t allowsMultipleSelection] ? @"many" : @"one";
    clickNow(w, rowAt(t, 0), 0); tell([NSString stringWithFormat:@"by hand (%@): click on row 0 selects %@", many, rowsOf(t)]);
    keyNow(w, NSDownArrowFunctionKey, 125, NSEventModifierFlagShift); keyNow(w, NSDownArrowFunctionKey, 125, NSEventModifierFlagShift); tell([@"by hand: shift down twice selects " stringByAppendingString:rowsOf(t)]);
    keyNow(w, NSUpArrowFunctionKey, 126, NSEventModifierFlagShift); tell([@"by hand: shift up selects " stringByAppendingString:rowsOf(t)]);
    clickNow(w, rowAt(t, 0), 0); clickNow(w, rowAt(t, 2), NSEventModifierFlagCommand); tell([@"by hand: command click on row 2 selects " stringByAppendingString:rowsOf(t)]);
    clickNow(w, rowAt(t, 2), NSEventModifierFlagCommand); tell([@"by hand: and again selects " stringByAppendingString:rowsOf(t)]);
    // the pages say only whether something moved: how many rows fit is another matter on each system
    clickNow(w, rowAt(t, 0), 0); CGFloat y = [t visibleRect].origin.y; NSScrollView *s = [t enclosingScrollView]; BOOL more = [t bounds].size.height > [s documentVisibleRect].size.height * 1.5;
    keyNow(w, NSEndFunctionKey, 119, 0); BOOL moved = fabs([t visibleRect].origin.y - y) > 1; tell([NSString stringWithFormat:@"by hand: End in a list that %@ %@", more ? @"goes on" : @"fits", moved ? @"scrolls" : @"stays"]);
    keyNow(w, NSHomeFunctionKey, 115, 0);
}

static void textByHand(NSWindow *w, NSPoint p) {
    clickNow(w, p, 0); NSTextView *e = (id)[w firstResponder]; if (!is(e, "NSTextView")) { tell(@"by hand: no text takes the keyboard"); return; }
    if (![e isEditable]) { tell(@"by hand: the text can't be changed"); return; }
    NSUInteger was = [[e string] length]; NSRange end = NSMakeRange(was, 0); [e setSelectedRange:end];
    [e insertText:@"ab\U0001F44D\U0001F3FDc" replacementRange:end]; NSString *(^typed)(void) = ^{ NSString *s = [e string]; return s.length >= was ? [[[s substringFromIndex:was] dataUsingEncoding:NSNonLossyASCIIStringEncoding] length] ? [[[NSString alloc] initWithData:[[s substringFromIndex:was] dataUsingEncoding:NSNonLossyASCIIStringEncoding] encoding:NSASCIIStringEncoding] autorelease] : @"" : @"less than before"; };
    tell([@"by hand: typed " stringByAppendingString:typed()]); if ([[e string] length] <= was) return;
    keyNow(w, NSLeftArrowFunctionKey, 123, 0); keyNow(w, 0x7F, 51, 0); tell([@"by hand: left and delete leave " stringByAppendingString:typed()]);
    keyNow(w, NSLeftArrowFunctionKey, 123, NSEventModifierFlagShift); tell([NSString stringWithFormat:@"by hand: shift left selects %lu", (unsigned long)[e selectedRange].length]);
    if ([[e string] length] > was) { [e setSelectedRange:NSMakeRange(was, [[e string] length] - was)]; keyNow(w, 0x7F, 51, 0); }  // as it was
}

static void wheelByHand(NSWindow *w, NSView *v) {
    NSScrollView *s = [v enclosingScrollView]; if (!s) { tell(@"by hand: nothing to scroll"); return; }
    __block int began = 0, moved = 0, ended = 0; NSNotificationCenter *c = [NSNotificationCenter defaultCenter]; CGFloat y = [[s contentView] bounds].origin.y;
    id a = [c addObserverForName:@"NSScrollViewWillStartLiveScrollNotification" object:s queue:nil usingBlock:^(NSNotification *n) { began++; }], b = [c addObserverForName:@"NSScrollViewDidLiveScrollNotification" object:s queue:nil usingBlock:^(NSNotification *n) { moved++; }], d = [c addObserverForName:@"NSScrollViewDidEndLiveScrollNotification" object:s queue:nil usingBlock:^(NSNotification *n) { ended++; }];
    for (int i = 0; i < 6; i++) { CGEventRef e = CGEventCreateScrollWheelEvent(NULL, kCGScrollEventUnitPixel, 1, i < 5 ? -20 : 0); CGEventSetIntegerValueField(e, kCGScrollWheelEventIsContinuous, 1); CGEventSetIntegerValueField(e, kCGScrollWheelEventScrollPhase, i == 0 ? 1 : i < 5 ? 2 : 4); [s scrollWheel:[NSEvent eventWithCGEvent:e]]; CFRelease(e); }
    [c removeObserver:a]; [c removeObserver:b]; [c removeObserver:d];
    tell([NSString stringWithFormat:@"by hand: the wheel %@; told begin %d, move %@, end %d", fabs([[s contentView] bounds].origin.y - y) > 1 ? @"scrolls" : @"moves nothing", began, moved ? @"yes" : @"no", ended]);
}

// What can be done with what is in a window: {name, how, thing}. How: click, choose N, segment N, tab N, type, row N, slide, tool, close, resize, right
static NSArray *possible(NSDictionary *w) {
    NSMutableArray *out = [NSMutableArray array]; NSCountedSet *names = [NSCountedSet set]; NSMutableArray *all = [NSMutableArray arrayWithArray:w[@"bar"]]; int fields = 0, rights = 0;
    #define CAN(what, way, n) do { NSString *base = [NSString stringWithFormat:@"%@%@", what, t[@"action"] && [t[@"action"] length] ? [NSString stringWithFormat:@" [%@]", t[@"action"]] : @""]; [names addObject:base]; NSUInteger k = [names countForObject:base]; \
        [out addObject:@{@"name": k > 1 ? [NSString stringWithFormat:@"%@ #%lu", base, k] : base, @"how": way, @"n": @(n), @"thing": t}]; } while (0)
    [all addObjectsFromArray:w[@"in"]];
    for (NSDictionary *t in all) {
        NSString *kind = t[@"kind"], *name = [NSString stringWithFormat:@"%@ '%@'", kind, t[@"name"] ?: t[@"text"]]; NSArray *items = t[@"items"];
        if (t[@"on"] && ![t[@"on"] boolValue]) continue;
        if ([kind isEqual:@"tool"]) { if ([t[@"action"] length]) CAN(name, @"tool", 0); }
        else if ([@[@"button", @"switch", @"colour", @"checkbox", @"radiobutton", @"link", @"menubutton", @"popupbutton", @"disclosuretriangle", @"tab"] containsObject:kind]) CAN(name, @"click", 0);
        else if ([kind isEqual:@"choice"]) { NSUInteger k = 0; for (NSUInteger i = 0; i < items.count && k < 3; i++) if (i != [t[@"value"] unsignedIntegerValue] && [items[i] length]) { k++; CAN(([NSString stringWithFormat:@"choice '%@'", items[i]]), @"choose", i); } }
        else if ([kind isEqual:@"segments"]) for (NSUInteger i = 0; i < items.count && i < 6; i++) CAN(([NSString stringWithFormat:@"segment %lu '%@'", i, items[i]]), @"segment", i);
        else if ([kind isEqual:@"tabs"]) for (NSUInteger i = 0; i < items.count && i < 10; i++) CAN(([NSString stringWithFormat:@"tab '%@'", items[i]]), @"tab", i);
        else if (([kind isEqual:@"field"] || [kind isEqual:@"editor"] || [kind isEqual:@"textfield"] || [kind isEqual:@"textarea"]) && fields++ < 3) CAN(name, @"type", 0);
        else if ([kind isEqual:@"slider"]) CAN(name, @"slide", 0);
        else if ([kind isEqual:@"stepper"]) CAN(name, @"step", 0);
        else if ([kind isEqual:@"table"] || [kind isEqual:@"outline"]) for (NSInteger i = 0; i < MIN([t[@"rows"] integerValue], 3); i++) CAN(([NSString stringWithFormat:@"%@ row %ld", kind, i]), @"row", i);
        if ([@[@"table", @"outline", @"editor", @"collection"] containsObject:kind] && rights++ < 2) CAN(([NSString stringWithFormat:@"right click on %@", kind]), @"right", 0);
        if (byHand && !t[@"drawn"]) {
            if ([kind isEqual:@"table"] || [kind isEqual:@"outline"]) CAN(([NSString stringWithFormat:@"by hand: rows of %@", kind]), @"hand rows", 0);
            if ([kind isEqual:@"field"] || [kind isEqual:@"editor"]) CAN(([NSString stringWithFormat:@"by hand: text in %@", name]), @"hand text", 0);
            if ([@[@"table", @"outline", @"editor", @"text", @"collection"] containsObject:kind] && [t[@"view"] enclosingScrollView]) CAN(([NSString stringWithFormat:@"by hand: wheel on %@", kind]), @"hand wheel", 0);
        }
    }
    return out;
}

static NSString *keyOf(NSDictionary *w, NSDictionary *p) { NSDictionary *t = p[@"thing"]; return t[@"drawn"] ? [NSString stringWithFormat:@"%p %@", w[@"window"], p[@"name"]] : [NSString stringWithFormat:@"%p %@ %@", t[@"view"], p[@"how"], [p[@"how"] isEqual:@"choose"] ? @"" : p[@"n"]]; }

// Who gets a click there? Not always the thing itself: something may lie over it.
static NSString *hitAt(NSWindow *w, NSPoint p, NSView *v) {
    NSView *top = [[w contentView] superview] ?: [w contentView], *hit = [top hitTest:[top superview] ? [[top superview] convertPoint:p fromView:nil] : p];
    for (NSView *x = hit; x; x = [x superview]) if (x == v) return nil;
    for (NSView *x = v; x; x = [x superview]) if (x == hit) return nil;
    return hit ? plainName(@(object_getClassName(hit))) : @"nothing";
}

// A step that can't be taken here (its menu item is off or not there, its button is missing) hides everything behind it, run after run, though its action is known from macOS. behind() sends that action itself.
static NSMenuItem *itemNamed(NSMenu *menu, NSArray *names, NSUInteger i) {
    for (NSMenuItem *x in [menu itemArray]) if (i < names.count && [some([x title]) ?: @"" isEqual:names[i]]) { NSMenuItem *y = i + 1 == names.count ? x : itemNamed([x submenu], names, i + 1); if (y) return y; }
    return nil;
}

static void sendByHand(NSDictionary *f) {
    SEL s = NSSelectorFromString(f[@"action"]); NSArray *names = [f[@"title"] componentsSeparatedByString:@" > "]; NSMenuItem *i = nil; id to = nil; NSString *in = f[@"in"];
    if (in) {  // a window's own control: who takes it is nearly always the window's controller or delegate, or stands in its responder chain
        for (NSWindow *w in [[NSApp windows] copy]) if (!to && [w isVisible] && [shorter(some([w title]) ?: @"", 50) isEqual:in]) {
            if (![w isKeyWindow] && [w canBecomeKeyWindow]) [w makeKeyAndOrderFront:nil];
            for (id x in @[[w windowController] ?: @0, [w delegate] ?: @0, [[w contentViewController] self] ?: @0, w]) if (!to && [x respondsToSelector:s]) to = x; }
    } else if ([names[0] isEqual:@"status item"]) { for (id x in statusItems()) if (!i) i = itemNamed(statusMenu(x), [names subarrayWithRange:NSMakeRange(1, names.count - 1)], 0); }
    else i = itemNamed([NSApp mainMenu], names, 0);
    if ([i action] == s) to = [i target]; if (!to) to = [NSApp targetForAction:s to:nil from:i];
    tell(in ? @"by hand: the window has no such control" : i ? @"by hand: its menu item is off" : @"by hand: it has no menu item");
    if (to) [NSApp sendAction:s to:to from:i ?: (id)NSApp]; else tell(@"by hand: nobody takes its action");
}

static bool disowned(NSWindow *w);

static void perform(NSDictionary *f) {
    NSDictionary *t = f[@"thing"]; NSString *how = f[@"how"]; NSInteger n = [f[@"n"] integerValue]; id v = t[@"view"]; NSWindow *w = f[@"window"];
    if ([how isEqual:@"by hand"]) { sendByHand(f); return; }
    if ([how isEqual:@"menu"]) {  // by its name: items come and go
        NSMutableArray *menus = [NSMutableArray array]; list([NSApp mainMenu], @"", @"", menus); NSArray *items = statusItems(); for (NSUInteger i = 0; i < items.count; i++) list(statusMenu(items[i]), [NSString stringWithFormat:@"s%lu", i], @"status item", menus);
        for (NSDictionary *m in menus) if ([m[@"name"] isEqual:f[@"title"]] && [m[@"action"] isEqual:f[@"action"]]) { if ([m[@"on"] boolValue]) press(m[@"path"]); else tell(@"is off now"); return; }
        tell(@"is gone now"); return;
    }
    if (([how isEqual:@"close"] || [how isEqual:@"resize"]) && (![w isVisible] || disowned(w))) { tell(@"is closed now"); return; }  // a function before may have closed it: "Close All"
    if ([how isEqual:@"close"]) { [w performClose:nil]; return; }
    if ([how isEqual:@"resize"]) { NSRect r = [w frame]; CGFloat dw = round(r.size.width * 0.2), dh = round([[w contentView] frame].size.height * 0.15); r.origin.y -= dh; r.size.width += dw; r.size.height += dh; [w setFrame:r display:YES]; return; }
    if ([how isEqual:@"tool"]) { [NSApp sendAction:[v action] to:[v target] from:v]; return; }
    if (![w isKeyWindow] && [w canBecomeKeyWindow]) [w makeKeyAndOrderFront:nil];
    if ([how isEqual:@"choose"]) { NSMenu *m = [v menu]; if (n < [m numberOfItems]) [m performActionForItemAtIndex:n]; }
    else if ([how isEqual:@"tab"]) [v selectTabViewItemAtIndex:n];
    else if ([how isEqual:@"segment"]) {
        NSRect r = [t[@"in window"] rectValue]; CGFloat all = 0, before = 0; NSInteger count = [v segmentCount];
        for (NSInteger i = 0; i < count; i++) { CGFloat one = [v widthForSegment:i] ?: r.size.width / count; if (i < n) before += one; if (i == n) before += one / 2; all += one; }
        postMouse(w, NSMakePoint(NSMinX(r) + before * r.size.width / MAX(all, 1), NSMidY(r)), 1, NO);
    } else if ([how isEqual:@"row"]) {
        NSRect r = [v convertRect:[v rectOfRow:n] toView:nil], seen = [t[@"in window"] rectValue]; r = NSIntersectionRect(r, seen); if (r.size.height < 2) return;
        NSPoint p = NSMakePoint(NSMinX(r) + MIN(r.size.width / 2, 90), NSMidY(r)); NSString *over = hitAt(w, p, v); if (over) tell([@"under it lies " stringByAppendingString:over]); postMouse(w, p, 1, NO);
    } else if ([how isEqual:@"slide"]) { NSRect r = [t[@"in window"] rectValue]; BOOL up = r.size.height > r.size.width; postMouse(w, NSMakePoint(NSMinX(r) + r.size.width * (up ? 0.5 : 0.75), NSMinY(r) + r.size.height * (up ? 0.75 : 0.5)), 1, NO); }
    else if ([how isEqual:@"step"]) { NSRect r = [t[@"in window"] rectValue]; postMouse(w, NSMakePoint(NSMidX(r), NSMinY(r) + r.size.height * 0.75), 1, NO); }
    else if ([how isEqual:@"right"]) { NSPoint p = middle(t); NSEvent *e = [NSEvent mouseEventWithType:NSEventTypeRightMouseDown location:p modifierFlags:0 timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil eventNumber:1 clickCount:1 pressure:1];
        NSMenu *m = [v menuForEvent:e]; NSMutableArray *names = [NSMutableArray array]; [m update]; for (NSMenuItem *i in [m itemArray]) if (![i isSeparatorItem] && ![i isHidden]) [names addObject:shorter(some([i title]) ?: @"", 60)]; tell(names.count ? [@"its menu: " stringByAppendingString:[names componentsJoinedByString:@" | "]] : @"no menu"); }
    else if ([how isEqual:@"hand rows"]) rowsByHand(w, v);
    else if ([how isEqual:@"hand text"]) { NSRect r = [t[@"in window"] rectValue]; textByHand(w, NSMakePoint(NSMinX(r) + MIN(r.size.width / 2, 60), NSMaxY(r) - MIN(r.size.height / 2, 14))); }
    else if ([how isEqual:@"hand wheel"]) wheelByHand(w, v);
    else if ([how isEqual:@"type"]) { NSRect r = [t[@"in window"] rectValue]; postMouse(w, NSMakePoint(NSMinX(r) + MIN(r.size.width / 2, 60), NSMaxY(r) - MIN(r.size.height / 2, 14)), 1, NO); postKeys(w, @"quartz"); }
    else { NSString *over = is(v, "NSView") ? hitAt(w, middle(t), v) : nil; if (over) tell([@"under it lies " stringByAppendingString:over]); postMouse(w, middle(t), 1, NO); }
}

static int cancelPanels(void) {  // panels that ask for a file: the system's own, and not what is explored
    int n = 0; for (NSWindow *w in [[NSApp windows] copy]) if ([w isVisible] && is(w, "NSSavePanel")) { n++; @try { [(NSSavePanel *)w cancel:nil]; } @catch (NSException *e) { } }
    return n;
}

static NSSet *ground;  // the windows that were there before the first step of a way
static NSMutableSet *owned;  // the windows that ever had a delegate
// Its delegate let go of it: closed for good. Electron's windows read what they lost if one is brought back and closed again; no person can do that, on macOS neither.
static bool disowned(NSWindow *w) { NSValue *v = [NSValue valueWithPointer:w]; if (!owned) owned = [NSMutableSet new]; if ([w delegate]) { [owned addObject:v]; return false; } return [owned containsObject:v]; }

static void backTo(NSSet *windows, NSDictionary *before) {  // away with what the function opened
    if (openMenu) { [openMenu cancelTracking]; [openMenu release]; openMenu = nil; }
    if (openPopover) { if ([openPopover isShown]) { [openPopover setAnimates:NO]; [openPopover close]; } [openPopover release]; openPopover = nil; }
    for (NSWindow *w in [[NSApp windows] copy]) {
        if ([w attachedSheet] && ![windows containsObject:[NSValue valueWithPointer:[w attachedSheet]]]) [w endSheet:[w attachedSheet] returnCode:NSModalResponseCancel];
        if ([w isMiniaturized]) [w deminiaturize:nil];
    }
    NSWindow *modal = [NSApp modalWindow]; if (modal && ![windows containsObject:[NSValue valueWithPointer:modal]]) { if ([modal respondsToSelector:@selector(cancel:)]) [modal performSelector:@selector(cancel:) withObject:nil]; if ([NSApp modalWindow] == modal) { [NSApp stopModalWithCode:NSModalResponseCancel]; [NSApp abortModal]; } }
    for (NSWindow *w in [[NSApp windows] copy]) if (mine(w) && [w level] < NSMainMenuWindowLevel && ![windows containsObject:[NSValue valueWithPointer:w]]) {
        NSDocument *d = [[w windowController] document]; if (d && [d windowControllers].count < 2) { [d updateChangeCount:NSChangeCleared]; [d close]; } if ([w isVisible]) [w orderOut:nil]; }
    for (NSDictionary *w in before[@"windows"]) {
        NSWindow *x = w[@"window"]; if (![[NSApp windows] containsObject:x]) continue;
        if (([x styleMask] & NSWindowStyleMaskFullScreen) && ![w[@"full"] boolValue]) [x toggleFullScreen:nil];
        if (![x isVisible]) { if (![ground containsObject:[NSValue valueWithPointer:x]] || disowned(x)) continue; [x orderFront:nil]; }  // an answered alert stays gone: the way to it is gone once more
        NSRect r = [x frame]; NSSize s = NSMakeSize([w[@"frame"][0] doubleValue], [w[@"frame"][1] doubleValue]); if (r.size.width != s.width || r.size.height != s.height) { r.origin.y += r.size.height - s.height; r.size = s; [x setFrame:r display:YES]; }
        if ([w[@"key"] boolValue] && ![x isKeyWindow]) [x makeKeyAndOrderFront:nil];
    }
}

static void put(NSDictionary *line) {
    NSData *d = nil; @try { d = [NSJSONSerialization dataWithJSONObject:line options:0 error:NULL]; } @catch (NSException *e) { }
    if (d && explored) { fwrite(d.bytes, 1, d.length, explored); fputc('\n', explored); fflush(explored); }
}

static NSString *stopped;  // where the first thread hangs, once it does

static NSDictionary *lookNow(void) { __block NSDictionary *d = nil; if (!onFirst(6, ^{ [held addObject:d = lookAll()]; })) { stopped = [heldBy() retain]; return nil; } return d; }

static BOOL again(NSArray *way) {  // the steps that lead to a place
    for (NSDictionary *f in way) { onFirst(0.3, ^{ @try { perform(f); } @catch (NSException *e) { } }); if (quiet(0.05, 1.5)) return NO; }
    usleep(450000); return YES;
}

static void tryAll(NSArray *what, NSArray *way, NSString *path, int depth);

static void part(NSString *name) {  // tells the border recorder (lab/seam), if it rides along, what the app does from now on
    static void (*say)(const char *); static BOOL asked; if (!asked) { asked = YES; say = dlsym(RTLD_DEFAULT, "seam_part"); }
    if (say) say(name.UTF8String);
}

static NSString *withoutActions(NSString *name) {  // private actions have other names on another system
    static NSRegularExpression *in; if (!in) in = [[NSRegularExpression regularExpressionWithPattern:@" \\[[^\\]\\[]*\\]" options:0 error:NULL] retain];
    return [in stringByReplacingMatchesInString:name options:0 range:NSMakeRange(0, name.length) withTemplate:@""];
}

static BOOL onRoad(NSString *name) { NSString *n = withoutActions(name); for (NSString *o in road) if ([o hasPrefix:n]) return YES; return NO; }

static BOOL tryUndo;
static void tryOne(NSDictionary *f, NSArray *way, NSString *path, int depth) {
    @autoreleasepool {
        NSString *name = path.length ? [NSString stringWithFormat:@"%@ / %@", path, f[@"name"]] : f[@"name"]; if ([seenThings containsObject:name] || stopped) return;
        BOOL leads = NO; if (onlyThese) { for (NSString *o in onlyThese) if ([o hasPrefix:name]) leads = YES; if (!leads) return; }
        if ([doneAlready containsObject:name] || (roadOnly && !onRoad(name))) return;
        if (exploreLeft <= 0 || CFAbsoluteTimeGetCurrent() > exploreEnd) return;
        [seenThings addObject:name]; exploreLeft--;
        NSDictionary *before = lookNow(); if (!before) return;
        NSMutableSet *there = [NSMutableSet set]; for (NSDictionary *w in before[@"windows"]) [there addObject:[NSValue valueWithPointer:w[@"window"]]];
        if (!depth) { [ground release]; ground = [there retain]; onFirst(4, ^{ for (NSWindow *x in [NSApp windows]) disowned(x); }); }
        put(@{@"begin": name}); SAY("does %s", name.UTF8String);
        @synchronized (outside) { [outside removeAllObjects]; }
        double t = CFAbsoluteTimeGetCurrent(); __block NSString *threw = nil; part(name);
        onFirstThread([^{ @try { perform(f); } @catch (NSException *e) { exceptions++; SAY("exception %s: %s", e.name.UTF8String, e.reason.UTF8String); SAY("thrown by %s", thrower(e).UTF8String); threw = [[NSString stringWithFormat:@"%@: %@", e.name, shorter(e.reason, 300)] retain]; } } copy]);
        NSString *hangs = quiet(0.06, 2.2); NSDictionary *after = hangs ? nil : lookNow();
        __block NSArray *did = @[]; __block BOOL pressed = NO; if (after) onFirst(4, ^{ [held addObject:did = difference(before, after)]; });
        if (after && !did.count && !threw && ![f[@"how"] isEqual:@"menu"] && ![f[@"how"] hasPrefix:@"hand"]) {
            usleep(120000); id v = f[@"thing"][@"view"]; pressed = [f[@"how"] isEqual:@"click"] && is(v, "NSButton");  // the second time as AppKit's own performClick: does it, which no half-closed sheet stops
            onFirstThread([^{ @try { if (pressed) [v performClick:nil]; else perform(f); } @catch (NSException *e) { exceptions++; } } copy]); hangs = quiet(0.06, 2.2); after = hangs ? nil : lookNow();
            if (after) onFirst(4, ^{ [held addObject:did = difference(before, after)]; });
            pressed = pressed && did.count;
        }
        part(@"");
        NSMutableDictionary *line = [NSMutableDictionary dictionaryWithObjectsAndKeys:name, @"name", f[@"how"], @"how", @(depth), @"depth", nil];
        if (![NSApp isActive]) line[@"behind"] = @YES;  // the app isn't the one in front: some clicks do nothing then
        if (f[@"at"]) line[@"at"] = f[@"at"];  // a menu item is known by its place too: its name may be in another language by now
        if (pressed) line[@"pressed"] = @YES;  // the click did nothing, performClick: did
        line[@"did"] = did; line[@"ms"] = @((int)((CFAbsoluteTimeGetCurrent() - t) * 1000)); if (threw) line[@"exception"] = threw;
        if (hangs ?: stopped) { line[@"held"] = hangs ?: stopped; put(line); stopped = [hangs ?: stopped retain]; return; }
        if ([f[@"how"] isEqual:@"resize"]) {  // where everything lies in a larger window
            NSMutableArray *places = [NSMutableArray array]; for (NSDictionary *w in after[@"windows"]) if (w[@"window"] == f[@"window"]) for (NSDictionary *e in w[@"in"]) if (telling(e) && places.count < 80) [places addObject:@[shown(e), e[@"at"]]];
            line[@"places"] = places;
        }
        // {"undo": true}: does Undo bring back what was there, and Redo what was done? Only where Undo is offered anew. What differs from before is told as "undone", from after as "redone": nothing is right.
        if (tryUndo && after && did.count) { BOOL offered = NO; for (NSArray *d in did) if ([d[0] isEqual:@"undo"] && ![d[1] isEqual:@"-"]) offered = YES;
            if (offered) for (int back = 1; back >= 0 && !stopped; back--) {
                onFirst(2, ^{ @try { NSUndoManager *u = [[[NSApp keyWindow] firstResponder] undoManager]; if (back) [u undo]; else [u redo]; } @catch (NSException *e) { line[back ? @"undo raises" : @"redo raises"] = [NSString stringWithFormat:@"%@: %@", e.name, shorter(e.reason, 200)]; } });
                NSDictionary *now = quiet(0.06, 2.2) ? nil : lookNow(); if (!now) break;
                onFirst(4, ^{ line[back ? @"undone" : @"redone"] = difference(back ? before : after, now); }); } }
        put(line);
        // What came by it: windows, or other things in the same one
        if (depth < 3 && did.count && ![f[@"how"] isEqual:@"resize"] && ![f[@"how"] isEqual:@"close"]) {
            NSMutableArray *fresh = [NSMutableArray new];
            onFirst(4, ^{ [held addObject:fresh]; NSMutableSet *old = [NSMutableSet set];
                for (NSDictionary *w in before[@"windows"]) for (NSDictionary *p in possible(w)) [old addObject:keyOf(w, p)];
              for (NSDictionary *w in after[@"windows"]) {
                BOOL isNew = ![there containsObject:[NSValue valueWithPointer:w[@"window"]]]; int k = 0;
                for (NSDictionary *p in possible(w)) if (isNew || ![old containsObject:keyOf(w, p)]) {
                    if (k++ >= (isNew ? 30 : 16)) break;
                    NSMutableDictionary *q = [[p mutableCopy] autorelease]; q[@"window"] = w[@"window"]; if (isNew) q[@"name"] = [NSString stringWithFormat:@"window '%@' > %@", shorter(w[@"title"], 50), p[@"name"]]; [fresh addObject:q]; }
              } });
            BOOL came = NO; for (NSArray *d in did) if ([d[0] isEqual:@"window comes"]) came = YES;
            if (fresh.count && came) usleep(450000);  // it is still being unfolded: a click now ends it half open, and macOS then takes no click for a while
            if (fresh.count) tryAll(fresh, [way arrayByAddingObject:f], name, depth + 1);
        }
        if (stopped) return;
        BOOL filled = NO; for (NSArray *d in did) if ([d[0] isEqual:@"full"]) filled = YES;
        if (filled) usleep(1300000);  // the way to a full screen takes its time, and nothing turns it back before it is there
        if (!onFirst(4, ^{ backTo(there, before); })) { stopped = [heldBy() retain]; return; }
        for (int i = 0; filled && i < 4; i++) {
            usleep(900000); __block BOOL still = NO;
            onFirst(4, ^{ for (NSDictionary *w in before[@"windows"]) { NSWindow *x = w[@"window"]; if ([[NSApp windows] containsObject:x] && (([x styleMask] & NSWindowStyleMaskFullScreen) != 0) != [w[@"full"] boolValue]) { still = YES; if (i) [x toggleFullScreen:nil]; } } });
            if (!still) break;
        }
        BOOL moved = NO; for (NSArray *d in did) if ([d[0] hasPrefix:@"window "]) moved = YES;
        NSString *h = quiet(moved ? 0.35 : 0.03, 1.8); if (h) stopped = [h retain];  // macOS takes no click for a moment after a window came or went
    }
}

static BOOL blocked(NSWindow *w) { NSWindow *modal = [NSApp modalWindow]; return [w attachedSheet] || (modal && modal != w && [w sheetParent] != modal); }  // a sheet or an alert has to be answered first

static BOOL still(NSDictionary *f) {  // is the thing still where it was?
    __block BOOL yes = YES;
    if ([f[@"how"] isEqual:@"menu"] || [f[@"how"] isEqual:@"by hand"]) return YES;
    onFirst(4, ^{ NSWindow *w = f[@"window"]; id v = f[@"thing"][@"view"]; yes = [[NSApp windows] containsObject:w] && [w isVisible] && !blocked(w); if (yes && v && is(v, "NSView")) yes = [v window] == w && ![v isHiddenOrHasHiddenAncestor]; });
    return yes;
}

static void tryAll(NSArray *what, NSArray *way, NSString *path, int depth) {
    int lost = 0;
    for (NSDictionary *f in what) {
        if (stopped || exploreLeft <= 0 || CFAbsoluteTimeGetCurrent() > exploreEnd) return;
        NSDictionary *g = f;
        if (!still(f)) {  // the step before took it away: once more on the way to it
            if (!way.count || lost++ > 2 || !again(way)) continue;
            __block NSDictionary *found = nil;
            onFirst(4, ^{ for (NSWindow *w in [[NSApp windows] copy]) if (mine(w) && !found) { NSDictionary *l = lookAt(w); for (NSDictionary *p in possible(l)) if ([f[@"name"] hasSuffix:p[@"name"]]) { NSMutableDictionary *q = [[p mutableCopy] autorelease]; q[@"window"] = w; q[@"name"] = f[@"name"]; [held addObject:found = q]; break; } } });
            if (!found) continue;
            g = found;
        }
        tryOne(g, way, path, depth);
        if (!depth && !stopped) onFirst(4, ^{ if (held.count > 400) [held removeAllObjects]; });
    }
}

static void inWindows(NSDictionary *look, NSMutableArray *to) {  // everything that can be done in the windows as they are, and wasn't yet
    for (NSDictionary *w in look[@"windows"]) if (!blocked(w[@"window"])) for (NSDictionary *p in possible(w)) {
        NSMutableDictionary *q = [p mutableCopy]; q[@"window"] = w[@"window"]; q[@"name"] = [NSString stringWithFormat:@"window '%@' > %@", shorter(w[@"title"], 50), p[@"name"]]; if (![seenThings containsObject:q[@"name"]]) [to addObject:q]; }
}

static void explore(NSString *file) {  // on the witness's own thread
    @autoreleasepool {
        NSDictionary *said = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:[NSString stringWithFormat:@"%s/%@", folder, file]] ?: [NSData data] options:0 error:NULL] ?: @{};
        char path[1100]; snprintf(path, sizeof path, "%s/explored.jsonl", folder); if (!explored) explored = fopen(path, "a");
        leaveAction = said[@"leave"] ? [[NSRegularExpression regularExpressionWithPattern:said[@"leave"] options:0 error:NULL] retain] : nil;
        leaveName = said[@"leave name"] ? [[NSRegularExpression regularExpressionWithPattern:said[@"leave name"] options:NSRegularExpressionCaseInsensitive error:NULL] retain] : nil;
        byHand = [said[@"by hand"] boolValue];
        tryUndo = [said[@"undo"] boolValue]; exploreLeft = [said[@"most"] integerValue] ?: 120; exploreEnd = CFAbsoluteTimeGetCurrent() + ([said[@"seconds"] doubleValue] ?: 40);
        doneAlready = [[NSMutableSet setWithArray:said[@"done"] ?: @[]] retain]; onlyThese = said[@"only"] ? [[NSMutableSet setWithArray:said[@"only"]] retain] : nil; seenThings = [NSMutableSet new];
        if (said[@"road"]) { road = [NSMutableSet new]; for (NSString *o in said[@"road"]) [road addObject:withoutActions(o)]; }
        signal(SIGUSR2, whereNow); { void *warm[4]; backtrace(warm, 4); }
        if (!onFirst(6, ^{ firstThread = pthread_self(); stayInside(); })) { put(@{@"end": @"the app doesn't answer"}); return; }
        __block int panels = 0; onFirst(4, ^{ panels = cancelPanels(); }); quiet(panels ? 0.5 : 0.05, 2);
        __block NSString *sees = @"no"; if (!doneAlready.count && !roadOnly) { onFirst(4, ^{ sees = settingsSeen(); }); put(@{@"settings seen": sees}); }
        NSDictionary *begin = lookNow(); if (!begin) { put(@{@"end": @"the app doesn't answer", @"held": stopped ?: @""}); return; }
        for (int i = 0; i < 3 && !stopped; i++) {  // an alert that is there already: nothing else can be tried before it is answered, and all menu items are off
            NSDictionary *now = begin; NSMutableArray *asks = [NSMutableArray new]; __block BOOL shut = NO;
            onFirst(4, ^{ [held addObject:asks]; for (NSDictionary *w in now[@"windows"]) shut = shut || blocked(w[@"window"]); if (shut) inWindows(now, asks); });
            if (!shut || !asks.count) break;
            tryAll(asks, @[], @"", 0); NSDictionary *next = stopped ? nil : lookNow(); if (!next) { put(@{@"end": @"the app doesn't answer", @"held": stopped ?: @""}); return; }
            begin = next;
        }
        NSMutableArray *menus = [NSMutableArray array]; for (NSDictionary *m in begin[@"menus"]) [menus addObject:@{@"name": m[@"name"], @"action": m[@"action"], @"on": m[@"on"], @"key": m[@"key"], @"mark": m[@"mark"]}];
        NSMutableArray *windows = [NSMutableArray array]; for (NSDictionary *w in begin[@"windows"]) [windows addObject:@{@"title": w[@"title"], @"class": plainName(w[@"class"]), @"size": w[@"size"], @"in": contents(w)}];
        if (!doneAlready.count) put(@{@"menus": menus, @"windows": windows, @"active": @([NSApp isActive]), @"key": [NSApp keyWindow] ? some([[NSApp keyWindow] title]) ?: @"" : @"none"});
        // The windows that are there, then the menus, the app's own commands and the standard ones in turn over all menus; windows' own buttons last.
        // First all that was done in this app on macOS, so that the two can be compared; what is left of the time goes to the rest.
        NSDictionary *b = [begin retain];  // for as long as the app lives
        for (int pass = road ? 0 : 1; pass < 2 && !stopped; pass++) {
        roadOnly = !pass; NSMutableArray *first = [NSMutableArray new], *own = [NSMutableArray array];
        onFirst(6, ^{ inWindows(b, first); });
        NSInteger all = exploreLeft; if (menus.count > 8 && pass) exploreLeft = MIN(exploreLeft, MAX(all / 2, all - (NSInteger)menus.count * 2)); NSInteger given = exploreLeft; double end = exploreEnd; if (menus.count > 8 && pass) exploreEnd = CFAbsoluteTimeGetCurrent() + (end - CFAbsoluteTimeGetCurrent()) * 0.45;
        tryAll(first, @[], @"", 0); exploreLeft = all - (given - exploreLeft); exploreEnd = end;
        NSCountedSet *alike = [NSCountedSet set];
        for (NSDictionary *m in b[@"menus"]) {
            NSString *action = m[@"action"], *name = m[@"name"], *over = [m[@"path"] stringByDeletingPathExtension]; NSRange n = NSMakeRange(0, name.length);
            if (![m[@"on"] boolValue] || !action.length || (leaveAction && [leaveAction firstMatchInString:action options:0 range:NSMakeRange(0, action.length)]) || (leaveName && [leaveName firstMatchInString:name options:0 range:n])) continue;
            NSString *kind = [NSString stringWithFormat:@"%@ %@", over, action]; [alike addObject:kind]; if ([alike countForObject:kind] > 3 && !roadOnly) continue;  // fonts, languages, documents opened lately
            [own addObject:@{@"name": [NSString stringWithFormat:@"menu %@ [%@]", name, action], @"how": @"menu", @"title": name, @"action": action, @"at": m[@"path"]}];
        }
        tryAll(own, @[], @"", 0);
        for (int round = 0; round < 3 && !stopped && exploreLeft > 0 && CFAbsoluteTimeGetCurrent() < exploreEnd; round++) {  // what has come into view since: another page of the window, what lay behind a sheet
            NSDictionary *now = lookNow(); if (!now) break; NSMutableArray *more = [NSMutableArray new]; onFirst(6, ^{ [held addObject:more]; inWindows(now, more); }); if (!more.count) break; tryAll(more, @[], @"", 0); }
        }
        roadOnly = NO; BOOL late = CFAbsoluteTimeGetCurrent() > exploreEnd;
        NSMutableArray *last = [NSMutableArray new];
        onFirst(4, ^{ for (NSDictionary *w in b[@"windows"]) { NSWindow *x = w[@"window"]; if (!mine(x) || last.count > 5) continue; NSString *t = shorter(w[@"title"], 50);
            if ([x styleMask] & NSWindowStyleMaskResizable) [last addObject:@{@"name": [NSString stringWithFormat:@"window '%@' > resize", t], @"how": @"resize", @"window": x}];
            if ([x styleMask] & NSWindowStyleMaskClosable) [last addObject:@{@"name": [NSString stringWithFormat:@"window '%@' > close", t], @"how": @"close", @"window": x}]; } });
        exploreLeft = MAX(exploreLeft, 6); exploreEnd = MAX(exploreEnd, CFAbsoluteTimeGetCurrent() + 6); tryAll(last, @[], @"", 0);
        if (!stopped) onFirst(4, ^{ goOutside(); });
        put(@{@"end": stopped ? @"held" : exploreLeft <= 6 ? @"as many as were asked for" : late || CFAbsoluteTimeGetCurrent() > exploreEnd ? @"time" : @"all", @"functions": @(seenThings.count)});
    }
}

static void behind(NSString *file) {  // on the witness's own thread, last of all: what macOS does behind a step that can't be taken here. {"road": as for explore, "leave", "leave name", "most", "seconds"}; writes behind.jsonl, so that nothing of it counts as working
    @autoreleasepool {
        NSDictionary *said = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:[NSString stringWithFormat:@"%s/%@", folder, file]] ?: [NSData data] options:0 error:NULL] ?: @{};
        char path[1100]; snprintf(path, sizeof path, "%s/behind.jsonl", folder); FILE *was = explored; explored = fopen(path, "a"); stopped = nil; onlyThese = nil; doneAlready = [[NSMutableSet setWithArray:said[@"done"] ?: @[]] retain]; seenThings = [NSMutableSet new];
        road = [NSMutableSet new]; for (NSString *o in said[@"road"]) [road addObject:withoutActions(o)]; roadOnly = YES;
        NSRegularExpression *leaves = said[@"leave"] ? [NSRegularExpression regularExpressionWithPattern:said[@"leave"] options:0 error:NULL] : nil, *names = said[@"leave name"] ? [NSRegularExpression regularExpressionWithPattern:said[@"leave name"] options:NSRegularExpressionCaseInsensitive error:NULL] : nil;
        NSRegularExpression *step = [NSRegularExpression regularExpressionWithPattern:@"^(?:menu (.+)|window '(.*?)' > (.+)) \\[([^\\[\\] ]+)\\](?: #\\d+)?$" options:0 error:NULL];
        if (onFirst(6, ^{ firstThread = pthread_self(); stayInside(); })) {
            NSDictionary *now = lookNow(); NSMutableSet *can = [NSMutableSet set], *asked = [NSMutableSet set]; NSMutableArray *todo = [NSMutableArray array]; onFirst(6, ^{ [held addObject:can];
                for (NSDictionary *m in now[@"menus"]) if ([m[@"on"] boolValue]) [can addObject:[@"menu " stringByAppendingString:m[@"name"]]];
                for (NSDictionary *w in now[@"windows"]) for (NSDictionary *p in possible(w)) [can addObject:withoutActions([NSString stringWithFormat:@"window '%@' > %@", shorter(w[@"title"], 50), p[@"name"]])]; });
            for (NSString *o in said[@"road"]) {
                NSString *first = [o componentsSeparatedByString:@" / "][0]; NSTextCheckingResult *r = [step firstMatchInString:first options:0 range:NSMakeRange(0, first.length)]; if (!r || [asked containsObject:first] || [can containsObject:withoutActions(first)]) continue; [asked addObject:first];
                NSString *(^part)(int) = ^NSString *(int k) { NSRange n = [r rangeAtIndex:k]; return n.location == NSNotFound ? nil : [first substringWithRange:n]; }; NSString *action = part(4), *title = part(1) ?: part(3);
                if ([leaves firstMatchInString:action options:0 range:NSMakeRange(0, action.length)] || [names firstMatchInString:title options:0 range:NSMakeRange(0, title.length)]) continue;
                NSMutableDictionary *f = [NSMutableDictionary dictionaryWithObjectsAndKeys:first, @"name", @"by hand", @"how", title, @"title", action, @"action", nil]; if (part(2)) f[@"in"] = part(2); [todo addObject:f];
            }
            exploreLeft = [said[@"most"] integerValue] ?: 60; exploreEnd = CFAbsoluteTimeGetCurrent() + ([said[@"seconds"] doubleValue] ?: 15); tryAll(todo, @[], @"", 0);
            if (!stopped) onFirst(4, ^{ goOutside(); });
            put(@{@"end": stopped ? @"held" : exploreLeft <= 0 ? @"as many as were asked for" : CFAbsoluteTimeGetCurrent() > exploreEnd ? @"time" : @"all", @"steps": @(todo.count)});
        } else put(@{@"end": @"the app doesn't answer"});
        roadOnly = NO; fclose(explored); explored = was;
    }
}

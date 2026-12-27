// See task.h.
static NSMutableArray *examples; static NSString *theFile, *theWord, *theSource; static int taskAt, taskEnd, step, held, ticks; static NSString *clicked, *savedText;
static id newborn(Class self, SEL _cmd, NSZone *z) { id o = NSAllocateObject(self, 0, z); [born addObject:[NSValue valueWithNonretainedObject:o]]; return o; }
static void unuse(Event *e) { for (int k = 0; k < e->kids; k++) { e->kid[k]->used = NO; unuse(e->kid[k]); } }
static int fits(Event *x, id me, NSInvocation *i, NSMutableDictionary *mine) {
    int score = 0; id a = [[living objectForKey:@(x->who)] nonretainedObjectValue]; if (a == me) score += 4; if (mine && [[mine objectForKey:@(x->who)] nonretainedObjectValue] == me) score += 8; if (!mine && ctx && x->who >= ctxRoot() && ![ctx objectForKey:@(x->who)]) score += 5;
    NSMethodSignature *s = [i methodSignature];
    for (int k = 0; k < x->argc && k + 2 < (int)[s numberOfArguments]; k++) {
        const char *t = bare([s getArgumentTypeAtIndex:k + 2]), *v = x->args[k]; if (*t == '@' && t[1] != '?' && *v == '"') { id o = nil; [i getArgument:&o atIndex:k + 2]; BOOL all = YES; const char *p = v; NSString *was = quoted(&p, &all); score += [o isKindOfClass:[NSString class]] && [was isEqualToString:o] ? 3 : -3; }
        else if (strchr("qQiIcCBsS", *t) && form(t).size <= 8) { long long n = 0; [i getArgument:&n atIndex:k + 2]; long long w = strtoll(v, 0, 10); score += !memcmp(&n, &w, form(t).size) ? 1 : -1; }
    }
    return score;
}
static BOOL borrowed(id me, SEL q, BOOL meta, NSInvocation *i) {
    static NSMutableSet *busy; if (!busy) busy = [NSMutableSet new]; if (borrowing > 8) return NO; NSMutableDictionary *mine = nil; for (NSMutableDictionary *c in ctxs) if (inCtx(c, me)) mine = c;
    Event *best = NULL; int most = -99; for (NSValue *v in examples) { Event *x = [v pointerValue]; if (x->sel != q || (*x->cls == '+') != meta || [busy containsObject:v] || ![me isKindOfClass:meta ? object_getClass(objc_getClass(x->cls + 1)) : objc_getClass(x->cls + 1)]) continue; int n = fits(x, me, i, mine) - (x->n >= taskEnd ? 6 : 0); if (n >= most) { most = n; best = x; } }
    if (!best || most <= -3) return NO; NSMutableDictionary *was = ctx; NSValue *key = [NSValue valueWithPointer:best];
    if (mine) ctx = mine; else if (meta) { } else if ([[living objectForKey:@(best->who)] nonretainedObjectValue] == me) ctx = nil; else if (ctx && best->who >= ctxRoot() && ![ctx objectForKey:@(best->who)]) { } else { ctx = [NSMutableDictionary dictionaryWithObject:@(best->who) forKey:@0]; [ctxs addObject:ctx]; }
    if (!meta) bind(best->who, me); if (getenv("PLAY_WHY")) say("T# WHY %s now %d kids %d ctx %p", sel_getName(q), now ? now->n : -9, now ? now->kids : 0, was); say("b %d %s %s", best->n, class_getName(object_getClass(me)), sel_getName(q)); idle = NO; [busy addObject:key]; borrowing++; BOOL used = best->used; unuse(best); NSMethodSignature *s = [i methodSignature];
    for (int k = 0; k < best->argc && k + 2 < (int)[s numberOfArguments]; k++) if (*bare([s getArgumentTypeAtIndex:k + 2]) == '@' && bare([s getArgumentTypeAtIndex:k + 2])[1] != '?') { id o = nil; [i getArgument:&o atIndex:k + 2]; learnIds(best->args[k], o); }
    Event *before = now, *part = lent; lent = best; best->live = i; now = best; play(best); now = before; lent = part; giveBack(best, i); best->live = nil; if (!used) unuse(best); borrowing--; [busy removeObject:key]; ctx = was; return YES;
}

// ---- the acts of a person, and what can be seen afterwards ----
static NSDocument *theDocument(void) { for (NSDocument *d in [[NSDocumentController sharedDocumentController] documents]) if ([[[d fileURL] lastPathComponent] isEqual:[theFile lastPathComponent]]) return d; return nil; }
static NSWindow *theWindow(void) { return [[[theDocument() windowControllers] lastObject] window]; }
static NSTextView *theText(void) { NSMutableArray *a = [NSMutableArray array]; windowOf(theWindow(), a); for (id v in a) if ([v isKindOfClass:[NSTextView class]] && [v isEditable]) return v; for (id v in a) if ([v isKindOfClass:[NSTextView class]]) return v; return nil; }
static void result(const char *what, BOOL yes, NSString *more) { int b = borrowing; borrowing = 0; say("T %s\t%s\t%s", what, yes ? "yes" : "no", [[more description] UTF8String] ?: ""); borrowing = b; }
static void key(NSString *c, NSUInteger flags, unsigned short code) { for (int up = 0; up < 2; up++) [NSApp postEvent:[NSEvent keyEventWithType:up ? NSKeyUp : NSKeyDown location:NSZeroPoint modifierFlags:flags timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[[NSApp keyWindow] windowNumber] context:nil characters:c charactersIgnoringModifiers:c isARepeat:NO keyCode:code] atStart:NO]; }
static OSErr openIt(void) {
    NSAppleEventDescriptor *me = [NSAppleEventDescriptor currentProcessDescriptor], *event = [NSAppleEventDescriptor appleEventWithEventClass:'aevt' eventID:'odoc' targetDescriptor:me returnID:-1 transactionID:0], *files = [NSAppleEventDescriptor listDescriptor];
    [files insertDescriptor:[NSAppleEventDescriptor descriptorWithFileURL:[NSURL fileURLWithPath:theFile]] atIndex:1]; [event setParamDescriptor:files forKeyword:'----']; AppleEvent reply = {typeNull, NULL}; return [[NSAppleEventManager sharedAppleEventManager] dispatchRawAppleEvent:[event aeDesc] withRawReply:&reply handlerRefCon:0];
}
static int inked(NSView *v) {  // places in the picture of this view that aren't its commonest colour
    NSRect r = [v visibleRect]; if (NSIsEmptyRect(r)) return 0; NSBitmapImageRep *b = [v bitmapImageRepForCachingDisplayInRect:r]; if (!b) return -1; [v cacheDisplayInRect:r toBitmapImageRep:b]; unsigned char *p = [b bitmapData]; long row = [b bytesPerRow], n = [b samplesPerPixel], w = [b pixelsWide], h = [b pixelsHigh]; if (!p) return -1;
    unsigned char *first = p + (h - 1) * row + (w - 1) * n; int k = 0; for (long y = 0; y < h; y++) for (long x = 0; x < w; x++) if (memcmp(p + y * row + x * n, first, MIN(n, 3))) k++; return k;
}
static BOOL has(NSString *t) {  // the source with the word at one place inside the word that was clicked
    NSRange c = [theSource rangeOfString:clicked]; for (NSUInteger k = 0; k <= c.length; k++) if ([t isEqualToString:[NSString stringWithFormat:@"%@%@%@", [theSource substringToIndex:c.location + k], theWord, [theSource substringFromIndex:c.location + k]]]) return YES; return NO;
}
static NSString *brief(NSString *t) { return !t ? @"nothing" : [[t length] > 60 ? [t substringToIndex:60] : t stringByReplacingOccurrencesOfString:@"\n" withString:@"/"]; }
static NSString *onDisk(void) { return [NSString stringWithContentsOfFile:theFile encoding:NSUTF8StringEncoding error:NULL]; }
static Event *top;  // the recording's outermost level
static void again(void) {  // what the app did for this document after the file was read stands in the recording once: it is played for the document that is opened now, too, whose objects are others
    unsigned long first = 0; for (int k = 0; k < top->kids; k++) { Event *x = top->kid[k]; if (x->n < taskAt || x->n >= taskEnd) continue; if (!first && x->kind == 'c') first = x->who; if (x->kind == 'c' && x->n > taskAt) break; x->used = NO; unuse(x); } for (NSNumber *n in [living allKeys]) if (first && [n unsignedLongValue] >= first) [living removeObjectForKey:n];
}
static int doStep(int n) {  // gives back how many ticks of quiet the next one waits for
    NSTextView *t = theText(); NSWindow *w = theWindow();
    switch (n) {
        case 0: { OSErr e = openIt(); say("T# open event %d", (int)e); return 100; }
        case 1: if (getenv("BARE_TELL")) { NSWindowController *c = [[theDocument() windowControllers] lastObject]; say("T# controllers %lu, nib name %s, path %s, loaded %d, owner %s", (unsigned long)[[theDocument() windowControllers] count], [[[c windowNibName] description] UTF8String], [[c windowNibPath] UTF8String], [c isWindowLoaded], object_getClassName([c owner])); [c window]; } result("a document of this file opens", theDocument() != nil, [NSString stringWithFormat:@"%s, %lu documents", object_getClassName(theDocument()), (unsigned long)[[[NSDocumentController sharedDocumentController] documents] count]]); result("its window is there", [w isVisible], [NSString stringWithFormat:@"%@ %@", [w title], NSStringFromRect([w frame])]);
            result("the window has the file's name", [[w title] isEqualToString:[theFile lastPathComponent]] || [[w title] isEqualToString:[[theFile lastPathComponent] stringByDeletingPathExtension]], [w title]); result("the text is in it", [[t string] isEqualToString:theSource], brief([t string])); int k = inked(t); result("the text is drawn", k > 100, [NSString stringWithFormat:@"%d places", k]); result("it has the keyboard", [w isKeyWindow], [[NSApp keyWindow] title]); return 5;
        case 2: { NSRange c = [[t string] rangeOfString:clicked]; if (!t || !c.length) { say("T# nothing to click"); return 5; } NSRange g = [[t layoutManager] glyphRangeForCharacterRange:c actualCharacterRange:NULL]; NSRect r = [[t layoutManager] boundingRectForGlyphRange:g inTextContainer:[t textContainer]]; NSPoint o = [t textContainerOrigin], p = [t convertPoint:NSMakePoint(o.x + NSMidX(r), o.y + NSMidY(r)) toView:nil];
            say("T# click %s", [NSStringFromPoint(p) UTF8String]); for (int up = 0; up < 2; up++) [NSApp postEvent:[NSEvent mouseEventWithType:up ? NSLeftMouseUp : NSLeftMouseDown location:p modifierFlags:0 timestamp:[[NSProcessInfo processInfo] systemUptime] windowNumber:[w windowNumber] context:nil eventNumber:0 clickCount:1 pressure:up ? 0 : 1] atStart:NO]; return 30; }
        case 3: { NSRange s = [t selectedRange], c = [theSource rangeOfString:clicked]; result("a click puts the caret there", s.length == 0 && s.location > c.location && s.location < NSMaxRange(c) && [w firstResponder] == t, [NSString stringWithFormat:@"%@, first responder %s", NSStringFromRange(s), object_getClassName([w firstResponder])]); for (NSUInteger k = 0; k < [theWord length]; k++) key([theWord substringWithRange:NSMakeRange(k, 1)], 0, 0); return 60; }
        case 4: result("typing arrives", has([t string]), brief([t string])); result("the document is marked as changed", [theDocument() isDocumentEdited], nil); result("nothing is in the file yet", [onDisk() isEqualToString:theSource], brief(onDisk())); key(@"s", NSCommandKeyMask, 1); return 150;
        case 5: savedText = [onDisk() retain]; result("Cmd+S puts it into the file", has(savedText), brief(savedText)); result("the mark is gone", ![theDocument() isDocumentEdited], nil); if (getenv("BARE_TELL")) { NSMenuItem *u = nil; for (NSMenuItem *m in [[NSApp mainMenu] itemArray]) for (NSMenuItem *x in [[m submenu] itemArray]) if ([[x keyEquivalent] isEqual:@"z"]) u = x; say("T# undo: text allows %d, its manager %p can %d, document's %p can %d, item %s %s to %s on %d", [t allowsUndo], [t undoManager], [[t undoManager] canUndo], [theDocument() undoManager], [[theDocument() undoManager] canUndo], [[u title] UTF8String], sel_getName([u action]), object_getClassName([NSApp targetForAction:[u action] to:nil from:u]), [u isEnabled]); } key(@"z", NSCommandKeyMask, 6); return 60;
        case 6: if (getenv("BARE_TELL")) say("T# after Cmd+Z: can undo %d redo %d level %ld key window %s", [[t undoManager] canUndo], [[t undoManager] canRedo], (long)[[t undoManager] groupingLevel], [[[NSApp keyWindow] title] UTF8String]); result("Cmd+Z takes the word back", [savedText length] && [[t string] isEqualToString:theSource], brief([t string])); key(@"Z", NSCommandKeyMask | NSShiftKeyMask, 6); return 60;
        case 7: result("Cmd+Shift+Z brings it again", [[t string] isEqualToString:savedText] && has(savedText), brief([t string])); key(@"s", NSCommandKeyMask, 1); return 150;
        case 8: key(@"w", NSCommandKeyMask, 13); return 100;
        case 9: result("Cmd+W closes it", theDocument() == nil, [NSString stringWithFormat:@"%lu documents", (unsigned long)[[[NSDocumentController sharedDocumentController] documents] count]]); if (!theDocument()) { again(); openIt(); } else say("T# still open, not opened again"); return 100;
        case 10: result("opened again it is all there", has([t string]), brief([t string])); return 5;
    }
    result("end", YES, nil); say("end"); _exit(0);
}
static BOOL taskTick(Event *next) {
    if (!top) top = now;
    if (next && next->n < taskAt) { step = 0; return NO; } static BOOL settled; if (!settled) { settled = YES; horizon = taskEnd; held = 60; ticks = 0; limit = clockNow() + 25; say("T# begins, %lu windows", (unsigned long)[[NSApp windows] count]); }
    if (step > 0 && next && next->kind == 'm') { ticks = 0; return NO; } if (!idle) { idle = YES; ticks = 0; } if (++ticks < held) return YES; ticks = 0; @try { held = doStep(step++); } @catch (NSException *x) { say("T# raises %s", [[x description] UTF8String]); held = 30; } return YES;
}
static void taskBegins(NSArray *late) {
    NSString *(^of)(const char *) = ^(const char *n) { return [NSString stringWithUTF8String:getenv(n) ?: ""]; }; examples = [late mutableCopy]; ctxs = [NSMutableArray new]; born = [NSMutableArray new]; taskAt = horizon = atoi(getenv("TASK")); taskEnd = atoi(getenv("TASK_END") ?: "0"); theFile = [of("TASK_FILE") retain]; theWord = [of("TASK_WORD") retain]; clicked = [of("TASK_CLICK") retain]; theSource = [onDisk() retain];
    for (int k = 0; k < nmade; k++) class_addMethod(object_getClass((id)made[k]), @selector(allocWithZone:), (IMP)newborn, "@@:^v");
    const char *b = getenv("TASK_BREAK") ?: ""; IMP nothing = imp_implementationWithBlock(^{ }), yes = imp_implementationWithBlock(^{ return YES; }), no = imp_implementationWithBlock(^{ return NO; });  // the controls: with this broken in Darling the task must not hold
    if (strstr(b, "insert")) class_replaceMethod([NSTextView class], @selector(insertText:replacementRange:), nothing, "v@:@{_NSRange=QQ}"); if (strstr(b, "click")) class_replaceMethod([NSTextView class], @selector(mouseDown:), nothing, "v@:@"); if (strstr(b, "write")) class_replaceMethod([NSDocument class], @selector(writeToURL:ofType:error:), yes, "c@:@@^@"); if (strstr(b, "menukeys")) class_replaceMethod([NSMenu class], @selector(performKeyEquivalent:), no, "c@:@"); if (strstr(b, "layout")) class_replaceMethod([NSLayoutManager class], @selector(drawGlyphsForGlyphRange:atPoint:), nothing, "v@:{_NSRange=QQ}{CGPoint=dd}"); if (strstr(b, "undo")) class_replaceMethod([NSUndoManager class], @selector(undo), nothing, "v@:"); if (strstr(b, "open")) class_replaceMethod([NSDocument class], @selector(showWindows), nothing, "v@:");
    NSString *nib = [[NSBundle mainBundle] objectForInfoDictionaryKey:@"NSMainNibFile"]; NSApplication *a = [NSApplication sharedApplication]; BOOL there = nib && [NSBundle loadNibNamed:nib owner:a]; say("T# main nib %s: %s, delegate %s, menu %lu", [nib UTF8String], there ? "loaded" : "not loaded", object_getClassName([a delegate]), (unsigned long)[[a mainMenu] numberOfItems]);
}

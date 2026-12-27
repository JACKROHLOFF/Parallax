// The Colors panel: opens as on macOS 27.3 and does what it did there, step by step. The steps and what changed were recorded in penc with no knowledge of Darling; written by make_tests.py (parallel/panels).
// 8 of the 39 recorded steps aren't judged (NO): they depend on the machine's fonts, dictionaries or colour profiles, or came differently in the stand-in that these panels were tried in first.
// Needs a window server. Corrected by correct_tests.py (parallel/fix-panels).
// ---- the player (parallel/panels/player.h) ----
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <stdio.h>

static NSMutableArray *outside; // what would have left the program
static NSArray *watched;        // the windows that count
static NSString *plain(NSString *s) { return s == nil ? @"" : [[s componentsSeparatedByCharactersInSet: [NSCharacterSet newlineCharacterSet]] componentsJoinedByString: @" "]; }

static NSString *nameOfView(id v, NSString *text) {
    if ([text length] > 0) return text;
    NSString *s = [v respondsToSelector: @selector(accessibilityLabel)] ? [v accessibilityLabel] : nil;
    if ([s length] == 0 && [v respondsToSelector: @selector(toolTip)]) s = [v toolTip];
    if ([s length] == 0 && [v isKindOfClass: [NSTextField class]]) s = [[v cell] placeholderString];
    return plain(s);
}

// One thing: kind, text, name, view, on, value, rows, action, items
static void look(NSView *v, NSMutableArray *out) {
    NSString *kind = nil, *text = @""; NSMutableDictionary *d = [NSMutableDictionary dictionary]; BOOL inner = YES; id c = v;
    if ([v isHidden]) return;
    if ([v isKindOfClass: [NSTextView class]]) { if (![c isFieldEditor]) { kind = [c isEditable] ? @"editor" : @"text"; text = [c string]; } inner = NO; }
    else if ([v isKindOfClass: [NSTextField class]]) { kind = [c isEditable] ? @"field" : @"text"; text = [c currentEditor] ? [[c currentEditor] string] : [c stringValue]; inner = NO; }
    else if ([v isKindOfClass: [NSPopUpButton class]]) { kind = @"choice"; text = [c titleOfSelectedItem]; [d setObject: [c itemTitles] forKey: @"items"]; [d setObject: [NSNumber numberWithInteger: [c indexOfSelectedItem]] forKey: @"value"]; inner = NO; }
    else if ([v isKindOfClass: [NSButton class]]) { kind = @"button"; text = [c imagePosition] == NSImageOnly ? @"" : [c title]; if ([[c cell] showsStateBy]) [d setObject: [NSNumber numberWithInteger: [c state]] forKey: @"value"]; inner = NO; }
    else if ([v isKindOfClass: [NSSegmentedControl class]]) {
        NSMutableArray *a = [NSMutableArray array]; for (NSInteger i = 0; i < [c segmentCount]; i++) [a addObject: [c labelForSegment: i] ?: @""];
        kind = @"segments"; text = [a componentsJoinedByString: @"|"]; inner = NO; }
    else if ([v isKindOfClass: [NSTableView class]]) { kind = [v isKindOfClass: [NSOutlineView class]] ? @"outline" : @"table"; [d setObject: [NSNumber numberWithInteger: [c numberOfRows]] forKey: @"rows"]; [d setObject: [NSNumber numberWithInteger: [c selectedRow]] forKey: @"value"]; }
    else if ([v isKindOfClass: [NSCollectionView class]]) kind = @"collection";
    else if ([v isKindOfClass: [NSImageView class]]) { kind = @"picture"; inner = NO; }
    else if ([v isKindOfClass: [NSScroller class]]) inner = NO;
    else if ([v isKindOfClass: [NSSlider class]]) { kind = @"slider"; inner = NO; }
    else if ([v isKindOfClass: [NSColorWell class]]) { kind = @"colour"; inner = NO; }
    if (kind != nil) {
        [d setObject: kind forKey: @"kind"]; [d setObject: plain(text) forKey: @"text"]; [d setObject: nameOfView(v, plain(text)) forKey: @"name"]; [d setObject: v forKey: @"view"];
        if ([v isKindOfClass: [NSControl class]]) { [d setObject: [NSNumber numberWithBool: [c isEnabled]] forKey: @"on"]; if ([c action]) [d setObject: NSStringFromSelector([c action]) forKey: @"action"]; }
        if (!([kind isEqual: @"picture"] && [[d objectForKey: @"name"] length] == 0)) [out addObject: d];
    }
    if (inner) for (NSView *sub in [[[v subviews] copy] autorelease]) look(sub, out);
}

static NSArray *thingsOf(NSWindow *w) {
    NSMutableArray *out = [NSMutableArray array];
    for (NSToolbarItem *i in [[w toolbar] items]) {
        NSNumber *on = [NSNumber numberWithBool: ![[[w toolbar] delegate] respondsToSelector: @selector(validateToolbarItem:)] || [(id) [[w toolbar] delegate] validateToolbarItem: i]];
        [out addObject: [NSDictionary dictionaryWithObjectsAndKeys: @"tool", @"kind", [i label], @"text", [i label], @"name", i, @"view", on, @"on", NSStringFromSelector([i action]), @"action", nil]];
    }
    look([w contentView], out);
    return out;
}

static NSString *shown(NSDictionary *t) {
    NSString *text = [[t objectForKey: @"text"] length] ? [t objectForKey: @"text"] : [t objectForKey: @"name"];
    return [NSString stringWithFormat: @"%@ '%@'%@", [t objectForKey: @"kind"], text, [t objectForKey: @"on"] && ![[t objectForKey: @"on"] boolValue] ? @" off" : @""];
}

// What a field was called when it came: the recorder lists the ways from there and calls the field so for as long as it stays
static NSMutableDictionary *called;
static NSString *calledFirst(NSDictionary *t) { return [called objectForKey: [NSValue valueWithNonretainedObject: [t objectForKey: @"view"]]] ?: [t objectForKey: @"name"]; }
static void remember(NSDictionary *seen) {
    NSMutableDictionary *now = [NSMutableDictionary dictionary];
    for (NSArray *things in [seen allValues]) for (NSDictionary *t in things) [now setObject: calledFirst(t) forKey: [NSValue valueWithNonretainedObject: [t objectForKey: @"view"]]];
    [called release]; called = [now retain];
}

static NSArray *visibleWindows(void) {
    NSMutableArray *out = [NSMutableArray array];
    for (NSWindow *w in [NSApp windows]) if ([w isVisible] && [w isKindOfClass: [NSPanel class]] && ![NSStringFromClass([w class]) hasPrefix: @"NSMenu"] && ![NSStringFromClass([w class]) hasPrefix: @"NSToolTip"]) [out addObject: w];
    return out;
}

static NSDictionary *lookAll(void) {
    NSMutableDictionary *d = [NSMutableDictionary dictionary];
    for (NSWindow *w in visibleWindows()) [d setObject: thingsOf(w) forKey: [NSValue valueWithNonretainedObject: w]];
    return d;
}

static NSDictionary *thingFor(NSArray *things, id view) { for (NSDictionary *t in things) if ([t objectForKey: @"view"] == view) return t; return nil; }

static NSArray *difference(NSDictionary *a, NSDictionary *b) {
    NSMutableArray *out = [NSMutableArray array];
    for (NSValue *w in b) {
        NSArray *was = [a objectForKey: w], *is = [b objectForKey: w]; NSWindow *window = [w nonretainedObjectValue];
        if (was == nil) {
            NSMutableArray *names = [NSMutableArray array]; for (NSDictionary *t in is) [names addObject: shown(t)];
            [out addObject: [NSString stringWithFormat: @"window comes: %@: %@", [window title], [names componentsJoinedByString: @", "]]]; continue; }
        for (NSDictionary *t in is) {
            NSDictionary *before = thingFor(was, [t objectForKey: @"view"]);
            if (before == nil) { [out addObject: [NSString stringWithFormat: @"+: %@", shown(t)]]; continue; }
            NSString *what = [NSString stringWithFormat: @"%@ '%@'", [t objectForKey: @"kind"], [before objectForKey: @"name"]];
            if (![[before objectForKey: @"text"] isEqual: [t objectForKey: @"text"]]) [out addObject: [NSString stringWithFormat: @"text: %@ = %@", what, [t objectForKey: @"text"]]];
            if ([t objectForKey: @"on"] && ![[before objectForKey: @"on"] isEqual: [t objectForKey: @"on"]]) [out addObject: [NSString stringWithFormat: @"on: %@ = %@", what, [[t objectForKey: @"on"] boolValue] ? @"true" : @"false"]];
            for (NSString *k in [NSArray arrayWithObjects: @"value", @"rows", nil])
                if ([t objectForKey: k] && ![[before objectForKey: k] isEqual: [t objectForKey: k]]) [out addObject: [NSString stringWithFormat: @"%@: %@ = %@", k, what, [t objectForKey: k]]];
        }
        for (NSDictionary *t in was) if (thingFor(is, [t objectForKey: @"view"]) == nil) [out addObject: [NSString stringWithFormat: @"-: %@", shown(t)]];
    }
    for (NSValue *w in a) if ([b objectForKey: w] == nil) [out addObject: [NSString stringWithFormat: @"window goes: %@", [[w nonretainedObjectValue] title]]];
    for (NSString *s in outside) [out addObject: [@"outside: " stringByAppendingString: s]];
    return out;
}

static void settle(void) {
    for (NSWindow *w in visibleWindows()) [w update];
}

// A segment as the mouse presses it: it is made the key one and that one is pressed
static void press(NSSegmentedControl *control, int index) {
    for (int i = 0; i < index; i++) [[control cell] makeNextSegmentKey];
    [control performClick: nil];
    for (int i = 0; i < index; i++) [[control cell] makePreviousSegmentKey];
}

// One step as the recorder names it: "button 'Guess' [_guess:]", "choice 'CMYK Sliders'", "table row 1 [selectColor:]", "field '0%' [adjustControls:] #2", "segment 0 '' [...]", "tool 'Pencils' [...]", "right click on table"
static int at = -1; // the field meant is the one with this number, when its name is not the recorded one
static BOOL again; // walking a way once more: what is chosen already may be chosen
static BOOL step(NSString *way) {
    NSArray *windows = watched; NSString *kind = [[way componentsSeparatedByString: @" "] objectAtIndex: 0], *label = @""; int nth = 1, index = 0, naming = 1;
    NSRange open = [way rangeOfString: @"'"], hash = [way rangeOfString: @" #" options: NSBackwardsSearch], close;
    if (hash.location != NSNotFound && [way length] - hash.location < 5) { nth = [[way substringFromIndex: hash.location + 2] intValue]; way = [way substringToIndex: hash.location]; }
    NSRange action = [way rangeOfString: @" [" options: NSBackwardsSearch]; NSString *selector = action.location == NSNotFound ? nil : [way substringWithRange: NSMakeRange(action.location + 2, [way length] - action.location - 3)];
    if (action.location != NSNotFound) way = [way substringToIndex: action.location];
    close = [way rangeOfString: @"'" options: NSBackwardsSearch];
    if (open.location != NSNotFound && close.location > open.location) label = [way substringWithRange: NSMakeRange(NSMaxRange(open), close.location - NSMaxRange(open))];
    if ([way hasPrefix: @"outline row "]) { index = [[way substringFromIndex: 12] intValue]; kind = @"outline"; }
    if ([way hasPrefix: @"table row "]) { index = [[way substringFromIndex: 10] intValue]; kind = @"table"; }
    if ([way hasPrefix: @"segment "]) { index = [[way substringFromIndex: 8] intValue]; kind = @"segments"; }
    BOOL right = [way hasPrefix: @"right click on "]; if (right) kind = [way substringFromIndex: 15];
    if ([kind isEqual: @"field"]) { // by the name it has had; failing that by the one it has; failing that by what it does
        int byFirst = 0, byName = 0;
        for (NSWindow *w in windows) if ([w isVisible]) for (NSDictionary *t in thingsOf(w)) if ([[t objectForKey: @"kind"] isEqual: kind] && (selector == nil || [[t objectForKey: @"action"] isEqual: selector])) { byFirst += [calledFirst(t) isEqual: label]; byName += [[t objectForKey: @"name"] isEqual: label]; }
        naming = byFirst >= nth ? 0 : byName >= nth ? 1 : 2;
        if (at >= 0) { naming = 2; nth = at + 1; at = -1; }
    }
    for (NSWindow *w in windows) if ([w isVisible]) for (NSDictionary *t in thingsOf(w)) {
        id v = [t objectForKey: @"view"]; BOOL on = ![t objectForKey: @"on"] || [[t objectForKey: @"on"] boolValue], choice = [kind isEqual: @"choice"];
        if (![[t objectForKey: @"kind"] isEqual: kind] || !on) continue;
        if (selector != nil && ![[t objectForKey: @"action"] isEqual: selector]) continue;
        if (choice) { if (![[t objectForKey: @"items"] containsObject: label] || (!again && [[t objectForKey: @"text"] isEqual: label])) continue; }
        else if (![kind isEqual: @"colour"] && ![kind isEqual: @"table"] && ![kind isEqual: @"outline"] && ![kind isEqual: @"segments"] && !right && naming < 2 && ![(naming ? [t objectForKey: @"name"] : calledFirst(t)) isEqual: label]) continue;
        if (--nth > 0) continue;
        if (right) {
            NSEvent *e = [NSEvent mouseEventWithType: NSRightMouseDown location: [v convertPoint: NSMakePoint(5, 5) toView: nil] modifierFlags: 0 timestamp: 0 windowNumber: [w windowNumber] context: nil eventNumber: 1 clickCount: 1 pressure: 1];
            NSMutableArray *names = [NSMutableArray array]; for (NSMenuItem *i in [[v menuForEvent: e] itemArray]) if (![i isSeparatorItem]) [names addObject: [i title]];
            [outside addObject: [names count] ? [@"its menu: " stringByAppendingString: [names componentsJoinedByString: @" | "]] : @"no menu"];
        } else if ([kind isEqual: @"tool"]) [NSApp sendAction: [v action] to: [v target] from: v];
        else if (choice) {
            NSMenuItem *item = [v itemWithTitle: label]; // one that is off changes nothing
            if (![item isEnabled] || ([item action] && [[item target] respondsToSelector: @selector(validateMenuItem:)] && ![[item target] validateMenuItem: item])) return YES;
            [v selectItem: item];
            if ([item action] && [item target]) [NSApp sendAction: [item action] to: [item target] from: item];
            else [NSApp sendAction: [v action] to: [v target] from: v];
        } else if ([kind isEqual: @"segments"]) press(v, index);
        else if ([kind isEqual: @"table"] || [kind isEqual: @"outline"]) { if (index >= [v numberOfRows]) return YES; [v selectRowIndexes: [NSIndexSet indexSetWithIndex: index] byExtendingSelection: NO]; [NSApp sendAction: [v action] to: [v target] from: v]; }
        else if ([kind isEqual: @"field"]) {
            if ([v currentEditor] == nil) [w makeFirstResponder: v];
            NSText *editor = [v currentEditor]; NSString *had = [editor string]; [editor setSelectedRange: [had hasPrefix: @"Unnamed"] ? NSMakeRange(6, 0) : NSMakeRange(0, [had length])]; // a field that is entered has all of it chosen
            for (int i = 0; i < 6; i++) [(NSTextView *) [v currentEditor] insertText: [@"quartz" substringWithRange: NSMakeRange(i, 1)]];
        } else {
            NSPoint middle = [v convertPoint: NSMakePoint(NSMidX([v bounds]), NSMidY([v bounds])) toView: [[w contentView] superview]];
            id hit = [[w contentView] hitTest: middle];
            if (hit != nil && hit != v && ![hit isDescendantOf: v] && ![v isDescendantOf: hit]) { [outside addObject: [@"under it lies " stringByAppendingString: NSStringFromClass([hit class])]]; v = hit; }
            if ([v isKindOfClass: [NSButton class]]) [v performClick: nil];
            else if ([v isKindOfClass: [NSControl class]]) [NSApp sendAction: [v action] to: [v target] from: v];
        }
        return YES;
    }
    return NO;
}

// The ways from TITLE's window, one after another in the recorder's order; a way's last step is what is looked at. Lines on OUT: "WAY <way>", "LACKS", "DID <change>".
static NSMutableArray *kept; // what is said goes in here when there is one
static void say(FILE *out, NSString *line) { if (kept != nil) [kept addObject: line]; else fprintf(out, "%s\n", [line UTF8String]); }

static NSString *opener; // the way that brought a second window; whoever doesn't go on in it leaves it first
static void go(FILE *out, NSString *way) {
    if (opener != nil && ![way hasPrefix: [opener stringByAppendingString: @" / "]]) {
        for (NSWindow *w in visibleWindows()) for (NSDictionary *t in thingsOf(w)) if ([[t objectForKey: @"name"] isEqual: @"Cancel"]) { [[t objectForKey: @"view"] performClick: nil]; break; }
        [opener release]; opener = nil;
    }
    NSArray *steps = [way componentsSeparatedByString: @" / "]; NSString *last = [steps lastObject]; NSRange inOther = [last rangeOfString: @"window '' > "];
    if (inOther.location == 0) last = [last substringFromIndex: 12];
    watched = visibleWindows(); [outside removeAllObjects]; settle();
    NSDictionary *before = lookAll(); remember(before); say(out, [@"WAY " stringByAppendingString: way]);
    if (!step(last)) { // the recorder went on from where it was; when that is closed by now, the way there is walked again
        again = YES; for (NSUInteger i = 0; i + 1 < [steps count]; i++) step([steps objectAtIndex: i]);
        again = NO;
        settle(); [outside removeAllObjects]; watched = visibleWindows(); before = lookAll(); remember(before);
        if ([steps count] == 1 || !step(last)) { say(out, @"LACKS"); return; }
    }
    settle();
    NSDictionary *after = lookAll(); remember(after);
    if ([after count] > [before count]) { [opener release]; opener = [way copy]; }
    for (NSString *line in difference(before, after)) say(out, [@"DID " stringByAppendingString: line]);
}
// ---- the walk ----

static int failures;
static const struct { const char *way; int at; BOOL judged; const char *did[24]; } steps[] = {
    {"tool 'Color Wheel' [_switchViewForToolbarItem:]", -1, YES, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:]", -1, YES, {"+: choice 'Grayscale Slider'", "+: text 'Brightness'", NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'RGB Sliders'", -1, YES, {"text: choice 'Grayscale Slider' = RGB Sliders", "value: choice 'Grayscale Slider' = 1", "+: text 'Red'", "+: field '255'", "+: text 'Green'", "+: field '255'", "+: text 'Blue'", "+: field '255'", "+: text 'Hex Color #'", "+: field 'FFFFFF'", "-: text 'Brightness'", NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'RGB Sliders' / field '255' [adjustControls:]", 0, YES, {"text: field '255' = 0", NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'RGB Sliders' / field '255' [adjustControls:] #2", 1, YES, {"text: field '255' = 0", "text: field 'FFFFFF' = 00FFFF", NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'RGB Sliders' / field '255' [adjustControls:] #3", 2, YES, {"text: field '255' = 0", "text: field '00FFFF' = 0000FF", NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'CMYK Sliders'", -1, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'CMYK Sliders' / field '87%' [adjustControls:]", 0, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'CMYK Sliders' / field '61%' [adjustControls:]", 1, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'CMYK Sliders' / field '0%' [adjustControls:]", 2, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'HSB Sliders'", -1, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'HSB Sliders' / field '38\302\260' [adjustControls:]", 0, NO, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'HSB Sliders' / field '0%' [adjustControls:]", 1, YES, {NULL}},
    {"tool 'Color Sliders' [_switchViewForToolbarItem:] / choice 'HSB Sliders' / field '100%' [adjustControls:]", 2, YES, {NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:]", -1, YES, {"+: choice 'Apple'", "+: choice ''", "+: table ''", "+: field 'Search'", "-: text 'Brightness'", "-: choice 'HSB Sliders'", "-: text 'Saturation'", "-: field ''", "-: field ''", "-: text 'Hue'", "-: field ''", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Web Safe Colors' [switchList:]", -1, YES, {"text: choice 'Apple' = Web Safe Colors", "value: choice 'Apple' = 0", "value: table '' = 5", "rows: table '' = 216", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Crayons' [switchList:]", -1, YES, {"text: choice 'Web Safe Colors' = Crayons", "value: choice 'Web Safe Colors' = 1", "value: table '' = 0", "rows: table '' = 48", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Developer' [switchList:]", -1, NO, {NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'New'", -1, YES, {"text: choice 'Developer' = Unnamed", "value: choice 'Developer' = 0", "text: choice '' = New", "value: choice '' = 1", "rows: table '' = 1", "+: segments '|'", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'New' / segment 0 '' [addOrRemoveColor:]", -1, YES, {"value: table '' = 1", "rows: table '' = 2", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'New' / segment 1 '' [addOrRemoveColor:]", -1, YES, {"value: table '' = 0", "rows: table '' = 1", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Open\342\200\246'", -1, YES, {"text: choice 'New' = Open\342\200\246", "value: choice 'New' = 2", "outside: asks for a file: Open Color Palette", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Rename\342\200\246'", -1, YES, {"text: choice 'Open\342\200\246' = Rename\342\200\246", "value: choice 'Open\342\200\246' = 3", "on: tool 'Color Wheel' = false", "on: tool 'Color Sliders' = false", "on: tool 'Color Palettes' = false", "on: tool 'Image Palettes' = false", "on: tool 'Pencils' = false", "window comes: : button 'Cancel', button 'Rename', text 'New name for color palette:', field 'Unnamed'", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Rename\342\200\246' / button 'Cancel' [endSheetReturningTag:]", -1, YES, {"on: tool 'Color Wheel' = true", "on: tool 'Color Sliders' = true", "on: tool 'Color Palettes' = true", "on: tool 'Image Palettes' = true", "on: tool 'Pencils' = true", "window goes:", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Rename\342\200\246' / button 'Rename' [endSheetReturningTag:]", -1, YES, {"on: tool 'Color Wheel' = true", "on: tool 'Color Sliders' = true", "on: tool 'Color Palettes' = true", "on: tool 'Image Palettes' = true", "on: tool 'Pencils' = true", "window goes:", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / choice 'Rename\342\200\246' / field 'Unnamed' [performClick:]", -1, YES, {"text: field 'Unnamed' = Unnamequartzd", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / table row 0 [selectColor:]", -1, YES, {NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / table row 1 [selectColor:]", -1, YES, {NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / table row 2 [selectColor:]", -1, YES, {NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / right click on table [selectColor:]", -1, YES, {"outside: no menu", NULL}},
    {"tool 'Color Palettes' [_switchViewForToolbarItem:] / field 'Search' [filterChanged:]", -1, YES, {"value: table '' = -1", "rows: table '' = 0", "text: field 'Search' = quartz", NULL}},
    {"tool 'Image Palettes' [_switchViewForToolbarItem:]", -1, YES, {"+: choice 'Spectrum'", "+: choice 'Palette'", "-: choice 'Rename\342\200\246'", "-: segments '|'", "-: choice 'Unnamed'", "-: table ''", "-: field 'quartz'", NULL}},
    {"tool 'Image Palettes' [_switchViewForToolbarItem:] / choice 'New from File...'", -1, YES, {"text: choice 'Palette' = New from File...", "value: choice 'Palette' = 1", "outside: asks for a file: New Color Palette", NULL}},
    {"tool 'Image Palettes' [_switchViewForToolbarItem:] / choice 'Rename...'", -1, YES, {NULL}},
    {"tool 'Pencils' [_switchViewForToolbarItem:]", -1, YES, {"+: text 'Licorice'", "-: choice 'Spectrum'", "-: choice 'New from File...'", NULL}},
    {"colour 'Generic Gray Gamma 2.2 Profile' [_colorWellAcceptedColor:]", -1, YES, {NULL}},
    {"button 'pick color' [_magnify:]", -1, YES, {NULL}},
    {"right click on collection", -1, YES, {"outside: no menu", NULL}},
};
static const char *const opening[] = {"tool 'Color Wheel'", "tool 'Color Sliders'", "tool 'Color Palettes'", "tool 'Image Palettes'", "tool 'Pencils'", "button 'pick color'", "collection ''", NULL};

static BOOL hears(id self, SEL _cmd, NSURL *url) { [outside addObject: [@"opens " stringByAppendingString: [url absoluteString]]]; return YES; }
@implementation NSOpenPanel (Hears)
- (NSInteger) runModal { [outside addObject: [@"asks for a file: " stringByAppendingString: [self title]]]; return NSCancelButton; }
@end

static BOOL counts(NSString *line) {
    for (NSString *s in [NSArray arrayWithObjects: @"text: ", @"value: ", @"on: ", @"rows: ", @"+: ", @"-: ", @"window comes: ", @"window goes: ", @"outside: ", nil]) if ([line hasPrefix: s]) return YES;
    return NO;
}
static NSString *trimmed(NSString *s) { while ([s hasSuffix: @" "]) s = [s substringToIndex: [s length] - 1]; return s; }

int main(void) { @autoreleasepool {
    NSArray *before; NSPanel *panel = nil;
    setvbuf(stdout, NULL, _IOLBF, 0);
    outside = [[NSMutableArray alloc] init];
    [NSApplication sharedApplication];
    class_replaceMethod(object_getClass([NSWorkspace sharedWorkspace]), @selector(openURL:), (IMP) hears, "c@:@");
    // the lists that the walk makes must not meet any of the user's own
    NSString *folder = [[NSSearchPathForDirectoriesInDomains(NSLibraryDirectory, NSUserDomainMask, YES) objectAtIndex: 0] stringByAppendingPathComponent: @"Colors"];
    NSArray *had = [[NSFileManager defaultManager] contentsOfDirectoryAtPath: folder error: NULL] ?: [NSArray array];
    for (NSString *file in had) if ([file hasPrefix: @"Unnamed"]) { printf("SKIP: there is a list %s already\n", [file UTF8String]); return 0; }
    [[NSUserDefaults standardUserDefaults] removeObjectForKey: @"NSColorPickerSlidersDefaults"];
    [[NSColorPanel sharedColorPanel] setShowsAlpha: NO];
    [[NSColorPanel sharedColorPanel] setMode: 6];
    [[NSColorPanel sharedColorPanel] setColor: [NSColor colorWithCalibratedWhite: 1.0000 alpha: 1]];

    before = visibleWindows();
    @try { [NSApp sendAction: @selector(orderFrontColorPanel:) to: nil from: nil]; } @catch (NSException *e) { printf("FAIL: raises %s\n", [[e description] UTF8String]); return 1; }
    settle();
    for (NSWindow *w in visibleWindows()) if (![before containsObject: w]) panel = (NSPanel *) w;
    if (panel == nil) { printf("FAIL: no panel comes\n"); return 1; }
    if (![[panel title] isEqual: @"Colors"]) { printf("FAIL: its title is %s\n", [[panel title] UTF8String]); failures++; }
    NSMutableArray *names = [NSMutableArray array];
    for (NSDictionary *t in thingsOf(panel)) if (![[t objectForKey: @"kind"] isEqual: @"colour"]) [names addObject: shown(t)];
    for (int i = 0; opening[i] != NULL; i++) {
        NSUInteger at = [names indexOfObject: [NSString stringWithUTF8String: opening[i]]];
        if (at == NSNotFound) { printf("FAIL: opens without %s\n", opening[i]); failures++; } else [names removeObjectAtIndex: at];
    }
    kept = [[NSMutableArray alloc] init];
    for (unsigned i = 0; i < sizeof(steps) / sizeof(*steps); i++) { @autoreleasepool {
        NSString *way = [NSString stringWithUTF8String: steps[i].way]; NSMutableArray *did = [NSMutableArray array];
        at = steps[i].at; [kept removeAllObjects];
        @try { go(stdout, way); } @catch (NSException *e) { [kept addObject: [@"RAISES " stringByAppendingString: [e description]]]; }
        for (NSString *line in kept) if (![line hasPrefix: @"WAY "]) [did addObject: trimmed([line hasPrefix: @"DID "] ? [line substringFromIndex: 4] : line)];
        for (int k = 0; steps[i].did[k] != NULL; k++) {
            NSString *wanted = [NSString stringWithUTF8String: steps[i].did[k]]; NSUInteger found = [did indexOfObject: wanted];
            if (found == NSNotFound) { printf("FAIL: %s\n      on macOS: %s\n      here: %s\n", steps[i].way, steps[i].did[k], [[did componentsJoinedByString: @"; "] UTF8String]); failures++; } else [did removeObjectAtIndex: found];
        }
        if (steps[i].judged && [did containsObject: @"LACKS"]) { printf("FAIL: not there: %s\n", steps[i].way); failures++; }
    } }
    for (NSString *file in [[NSFileManager defaultManager] contentsOfDirectoryAtPath: folder error: NULL]) if ([file hasPrefix: @"Unnamed"] && ![had containsObject: file]) [[NSFileManager defaultManager] removeItemAtPath: [folder stringByAppendingPathComponent: file] error: NULL];

    printf("%d steps, %s\n", (int) (sizeof(steps) / sizeof(*steps)), failures ? "FAIL" : "PASS");
    return failures != 0;
} }

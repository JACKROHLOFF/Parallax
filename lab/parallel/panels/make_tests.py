#!/usr/bin/env python3
"""make_tests.py [PANELS]: writes tests/appkit-panel-*.m, one guest test for each panel, each in one file: a walk that the recorder took through the panel on macOS 27.3, step by step, with what changed there.

The walk is the recorded one of which the most steps came the same in the stand-in (PANELS, built by native/run.sh); the steps that didn't, and what depends on the machine (dictionaries, fonts, colour profiles), stay
out of the test and stand in it as a comment with their number. So a test holds only facts of macOS, and a Darling that fails one differs from macOS."""
import collections, concurrent.futures, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "native")]
panels = sys.argv[1] if len(sys.argv) > 1 else "/nowhere"
sys.argv = ["replay.py", panels, "/nowhere"]
import panel_facts as facts
import replay

SHOW = {"spelling": ("showGuessPanel:", "Spelling and Grammar"), "substitutions": ("orderFrontSubstitutionsPanel:", "Substitutions"), "colours": ("orderFrontColorPanel:", "Colors"), "fonts": ("orderFrontFontPanel:", "Fonts")}
NAMES = {"colours": "colors"}
MACHINE = re.compile(r"rows: table 'suggested corrections'|value: table 'suggested corrections'|rows: outline|field '\d+%'|field '\d+°'|rows: table '' = 51|color profile")
c = lambda s: '"' + "".join(ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "\\" + ch if ch in '"\\' else "".join(f"\\{b:03o}" for b in ch.encode()) for ch in s) + '"'

FRAME = r'''// %(title)s: opens as on macOS 27.3 and does what it did there, step by step. The steps and what changed were recorded in %(app)s with no knowledge of Darling; written by make_tests.py (parallel/panels).
// %(left)d of the %(all)d recorded steps aren't judged (NO): they depend on the machine's fonts, dictionaries or colour profiles, or came differently in the stand-in that these panels were tried in first.
// Needs a window server.
%(player)s
static int failures;
static const struct { const char *way; int at; BOOL judged; const char *did[24]; } steps[] = {
%(steps)s
};
static const char *const opening[] = {%(opening)s, NULL};
%(hooks)s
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
%(prepare)s
    before = visibleWindows();
    @try { %(open)s } @catch (NSException *e) { printf("FAIL: raises %%s\n", [[e description] UTF8String]); return 1; }
    settle();
    for (NSWindow *w in visibleWindows()) if (![before containsObject: w]) panel = (NSPanel *) w;
    if (panel == nil) { printf("FAIL: no panel comes\n"); return 1; }
    if (![[panel title] isEqual: @"%(name)s"]) { printf("FAIL: its title is %%s\n", [[panel title] UTF8String]); failures++; }
    NSMutableArray *names = [NSMutableArray array];
    for (NSDictionary *t in thingsOf(panel)) if (![[t objectForKey: @"kind"] isEqual: @"colour"]) [names addObject: shown(t)];
    for (int i = 0; opening[i] != NULL; i++) {
        NSUInteger at = [names indexOfObject: [NSString stringWithUTF8String: opening[i]]];
        if (at == NSNotFound) { printf("FAIL: opens without %%s\n", opening[i]); failures++; } else [names removeObjectAtIndex: at];
    }
    kept = [[NSMutableArray alloc] init];
    for (unsigned i = 0; i < sizeof(steps) / sizeof(*steps); i++) { @autoreleasepool {
        NSString *way = [NSString stringWithUTF8String: steps[i].way]; NSMutableArray *did = [NSMutableArray array];
        at = steps[i].at; [kept removeAllObjects];
        @try { go(stdout, way); } @catch (NSException *e) { [kept addObject: [@"RAISES " stringByAppendingString: [e description]]]; }
        for (NSString *line in kept) if (![line hasPrefix: @"WAY "]) [did addObject: trimmed([line hasPrefix: @"DID "] ? [line substringFromIndex: 4] : line)];
        for (int k = 0; steps[i].did[k] != NULL; k++) {
            NSString *wanted = [NSString stringWithUTF8String: steps[i].did[k]]; NSUInteger found = [did indexOfObject: wanted];
            if (found == NSNotFound) { printf("FAIL: %%s\n      on macOS: %%s\n      here: %%s\n", steps[i].way, steps[i].did[k], [[did componentsJoinedByString: @"; "] UTF8String]); failures++; } else [did removeObjectAtIndex: found];
        }
        if (steps[i].judged && [did containsObject: @"LACKS"]) { printf("FAIL: not there: %%s\n", steps[i].way); failures++; }
    } }
%(after)s
    printf("%%d steps, %%s\n", (int) (sizeof(steps) / sizeof(*steps)), failures ? "FAIL" : "PASS");
    return failures != 0;
} }
'''
HOOKS = r'''
@implementation NSWorkspace (Hears)
- (BOOL) openURL: (NSURL *) url { [outside addObject: [@"opens " stringByAppendingString: [url absoluteString]]]; return YES; }
@end
@implementation NSOpenPanel (Hears)
- (NSInteger) runModal { [outside addObject: [@"asks for a file: " stringByAppendingString: [self title]]]; return NSCancelButton; }
@end
'''
TEXT = r'''    NSWindow *window = [[NSWindow alloc] initWithContentRect: NSMakeRect(100, 100, 400, 200) styleMask: NSTitledWindowMask backing: NSBackingStoreBuffered defer: NO];
    NSTextView *text = [[NSTextView alloc] initWithFrame: [[window contentView] bounds]];
    [text setString: @"quartz"]; [[window contentView] addSubview: text]; [NSApp activateIgnoringOtherApps: YES]; [window makeKeyAndOrderFront: nil]; [window makeMainWindow]; [window makeFirstResponder: text];
'''


def write(panel, app, holds, ways, answers):
    lines = replay.script(panel, (999, 999), holds, ways); at = {}; pending = -1
    for x in lines:
        if x.startswith("AT "): pending = int(x[3:])
        elif x.startswith("WAY "): at.setdefault(x[4:], []).append(pending); pending = -1
    steps = []; left = 0; prepare = TEXT; after = ""; seen_walk = False
    for i, (way, how, did) in enumerate(ways):
        if i and way.startswith("tool 'Color Wheel'") and " / " not in way: left += len(ways) - i; break  # one walk is enough
        number = at[way].pop(0); want = [x for d in did if (x := replay.told(d))]; got = answers[i][1] if i < len(answers) else None
        if panel == "fonts": want = [x for x in want if not replay.LISTED.match(x)]; got = got and [x for x in got if not replay.LISTED.match(x)]
        if got is None or collections.Counter(want) != collections.Counter(got) or "quartzquartz" in " ".join(did) or how in ("resize", "close") or "Remove'" in way:
            left += 1
            if how not in ("resize", "close") and "Remove'" not in way: steps.append(f"    {{{c(way)}, {number}, NO, {{NULL}}}},")  # walked, for what comes after it, and not judged
            continue
        wanted = [x for x in want if not MACHINE.search(x) and not x.endswith(" colour") and "colour" not in x and not x.startswith("window comes: Open Color") and not x.startswith("window comes: New Color")]
        files = [x.replace("window comes: ", "outside: asks for a file: ").rstrip(":") for x in want if x.startswith(("window comes: Open Color", "window comes: New Color"))]
        steps.append(f"    {{{c(way)}, {number}, YES, {{{', '.join(map(c, wanted + files))}{', ' if wanted + files else ''}NULL}}}},")
    opening = [x for x in holds if not x.startswith("colour ") and not re.fullmatch(r"text '(Colors|Substitutions|Spelling and Grammar|Fonts)'", x) and not (panel == "fonts" and replay.LISTED.match(x)) and not (x.startswith("field ") and panel != "spelling") and not (panel == "fonts" and x == replay.PLEASE)]
    first = lambda name: next((re.search(rf"value: button '{name}' = (\d)", d) for _, _, did in ways for d in did if re.search(rf"value: button '{name}' = (\d)", d)), None)
    if panel == "substitutions":
        for name, call in (("Smart Quotes", "AutomaticQuoteSubstitution"), ("Smart Dashes", "AutomaticDashSubstitution"), ("Text Replacement", "AutomaticTextReplacement"), ("Smart Links", "AutomaticLinkDetection")):
            if m := first(name): prepare += f"    [text set{call}Enabled: {'YES' if m[1] == '0' else 'NO'}];\n"
    if panel == "spelling": prepare = "    // no text has the focus: the panel works on its own word\n"
    if panel == "colours":
        color = next((l.split() for l in lines if l.startswith("COLOR ")), None); alpha = "ALPHA 1" in lines
        value = f"[NSColor colorWithCalibratedWhite: {float(color[2]):.4f} alpha: 1]" if color[1] == "white" else f"[NSColor colorWithSRGBRed: {color[2]} green: {color[3]} blue: {color[4]} alpha: 1]"
        prepare = r'''    // the lists that the walk makes must not meet any of the user's own
    NSString *folder = [[NSSearchPathForDirectoriesInDomains(NSLibraryDirectory, NSUserDomainMask, YES) objectAtIndex: 0] stringByAppendingPathComponent: @"Colors"];
    NSArray *had = [[NSFileManager defaultManager] contentsOfDirectoryAtPath: folder error: NULL] ?: [NSArray array];
    for (NSString *file in had) if ([file hasPrefix: @"Unnamed"]) { printf("SKIP: there is a list %s already\n", [file UTF8String]); return 0; }
''' + f"    [[NSColorPanel sharedColorPanel] setShowsAlpha: {'YES' if alpha else 'NO'}];\n    [[NSColorPanel sharedColorPanel] setMode: 6];\n    [[NSColorPanel sharedColorPanel] setColor: {value}];\n"
        after = r'''    for (NSString *file in [[NSFileManager defaultManager] contentsOfDirectoryAtPath: folder error: NULL]) if ([file hasPrefix: @"Unnamed"] && ![had containsObject: file]) [[NSFileManager defaultManager] removeItemAtPath: [folder stringByAppendingPathComponent: file] error: NULL];
'''
    if panel == "fonts":
        size = next((l.split()[2] for l in lines if l.startswith("FONT")), None)
        prepare = (TEXT + f"    [[NSFontManager sharedFontManager] setSelectedFont: [NSFont userFontOfSize: {size}] isMultiple: NO];\n") if size else ""
    action, name = SHOW[panel]
    source = FRAME % {"title": f"The {name} panel", "app": app, "left": left, "all": len(ways), "player": re.sub(r"^// player\.h:.*\n// the guest.*\n", "// ---- the player (parallel/panels/player.h) ----\n", (HERE / "player.h").read_text(), flags=re.M) + "// ---- the walk ----\n",
        "steps": "\n".join(steps), "opening": ", ".join(map(c, opening)), "hooks": HOOKS, "prepare": prepare, "open": f"[NSApp sendAction: @selector({action}) to: nil from: nil];", "name": name, "after": after}
    path = HERE / "tests" / f"appkit-panel-{NAMES.get(panel, panel)}-as-recorded.m"; path.parent.mkdir(exist_ok=True); path.write_text(source)
    print(f"{path.name}: {sum(', YES, {' in x for x in steps)} steps of {app}")


best = {}
for story in facts.stories(facts.FARM):
    app, panel, size, holds, ways = story
    if panel not in SHOW: continue
    best.setdefault(panel, []).append(story)
for panel, stories in best.items():
    with concurrent.futures.ThreadPoolExecutor(4) as pool: played = list(pool.map(replay.play, stories))
    ranked = []
    for story, lines in zip(stories, played):
        answers = []
        for line in lines:
            if line.startswith("WAY "): answers.append([line[4:], []])
            elif line == "LACKS": answers[-1][1] = None
            elif line.startswith("DID ") and answers and answers[-1][1] is not None: answers[-1][1].extend(filter(None, [replay.mine(line[4:])]))
        end = next((i for i, (w, _, _) in enumerate(story[4]) if i and w.startswith("tool 'Color Wheel'") and " / " not in w), len(story[4]))
        same = {w for (w, _, did), (_, got) in zip(story[4][:end], answers) if got is not None and collections.Counter(x for d in did if (x := replay.told(d))) == collections.Counter(got)}
        ranked.append((len(same), -len(story[4]), story[0], story, answers))
    _, _, _, (app, _, size, holds, ways), answers = max(ranked, key=lambda r: r[:3])
    write(panel, app, holds, ways, answers)

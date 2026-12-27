#!/usr/bin/env python3
"""api_coverage.py: how much of macOS's public interface have the recordings of real apps ever touched, does another list of apps still bring new calls, and what do apps use that no recording shows?

    api_coverage.py                 the curve, the areas, the most linked and never recorded methods
    api_coverage.py AREA            one area (its name's beginning): what was touched, what apps link and nobody recorded
    api_coverage.py --json OUT      the same for machines (out/api_coverage.json)

"learned/real", "91 % of the answers right" and farm/causes.py all rest on the border recordings: they can't be wrong about what isn't in them, and say nothing about it. New here: that blind spot, measured. (compat/demand counts
what apps link and Darling lacks; compat/survey.py counts names in Darling; neither looks at what was ever recorded.)

touched     (class, method) that an app sent in a recording, counted at the public class that declares it; the public interface is what the factory asked macOS about (factory/objc/learned, "has"), Objective-C only
linked      method names that surveyed apps carry in their files (compat/demand/needs), and don't have themselves. A name says nothing about the class: only names that at most OWNERS (3) public classes declare are counted,
            and a name counts as recorded if it was sent to any class at all. Whether the app ever sends it isn't known. Apps on Chromium count as one (as in compat/demand/methods.py)
curve       the pairs that so many apps show together, the mean over ORDERS (60) random orders with a fixed seed; next app: pairs seen in one app only / apps (Good and Turing's estimate); growth: b in pairs = a * apps^b over the later half
No blind list is read (common.py)."""
import collections, functools, json, math, os, random, re, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "seam")]
import common, gates, seam

OWNERS, ORDERS = int(os.environ.get("OWNERS", "3")), int(os.environ.get("ORDERS", "60"))
# area: (classes, or methods by name). A pair belongs to the first that fits.
AREAS = [(n, re.compile(c), re.compile(m or "(?!)")) for n, c, m in [
    ("accessibility", r"NSAccessibility", r"[Aa]ccessibility"), ("drag and drop", r"NSDragging|NSFilePromise", r"[dD]ragg(?:ing|ed)|DropOperation|[dD]ragOperation|DropRow|DropItem"), ("services", r"NSServices|NSSharing", r"Services(?:Menu|Provider)|validRequestorForSendType"),
    ("printing", r"NSPrint|NSPageLayout", r"[pP]rint(?:Operation|Document|Info|Panel|View)|^.print:"), ("pasteboard", r"NSPasteboard", r"Pasteboard"), ("undo", r"NSUndoManager", r"[uU]ndo"),
    ("documents and versions", r"NSDocument|NSFile(?:Wrapper|Version|Coordinator)|NSPersistentDocument", r"[dD]ocument(?:Edited|Controller)"), ("open and save panels", r"NS(?:Save|Open)Panel", ""), ("colour and font panels", r"NS(?:Color|Font)(?:Panel|Picker|Well|Manager)", ""),
    ("alerts and sheets", r"NSAlert", r"Sheet"), ("windows and screens", r"NS(?:Window|Panel|Screen)", ""), ("menus", r"NSMenu|NSPopUpButton|NSStatus", ""), ("toolbars", r"NSToolbar|NSSearchToolbar|NSSharingServicePickerToolbar", ""), ("touch bar", r"NS\w*TouchBar", r"TouchBar"),
    ("tables, outlines, collections", r"NS(?:Table|Outline|Collection|Browser|Rule|Diffable|Tree)", ""), ("text system", r"NS(?:Text(?!Field|Input)|Layout(?:Manager)|Ruler|Glyph|Typesetter|ParagraphStyle|AttributedString|MutableAttributed)", ""), ("text input and spelling", r"NSTextInput|NSSpell|IMK|NSCandidate", ""),
    ("split views, tabs, popovers", r"NS(?:Split|Tab|Popover|Stack|Page|Scroll|Clip)", ""), ("controls and cells", r"NS(?:Control|Cell|Button|TextField|Slider|Stepper|Segment|Combo|Switch|Level|Date(?:Picker)|Path|Token|SecureText|SearchField|ProgressInd|Box|Image(?:View|Cell)|Form|Matrix|ActionCell|Scrubber|Scroller)", ""),
    ("views, controllers, events", r"NS(?:View|Responder|Application|Event|Gesture|Click|Pan|Press|Magnif|Rotation|Tracking|Cursor|Nib|Storyboard|Controller|ObjectController|ArrayController|UserDefaultsController|Appearance|Visual|Glass|Haptic|Layout)", ""),
    ("drawing", r"NS(?:Image|Bitmap|Bezier|Color|Font|Gradient|Shadow|Graphics|OpenGL|PDF|EPS|CI|Custom)", ""), ("animation and layers", r"CA[A-Z]|NSAnimation|NSViewAnimation", ""),
    ("web view", r"WK|WebView|WebPref|WebFrame|DOM|Web[A-Z]|JS", ""), ("PDF", r"PDF", ""), ("network", r"NSURL(?:Session|Conn|Protocol|Cache|Cred|Auth|Request|Resp|Download)|NSMutableURLReq|NSHTTP|NSStream|NSInputStream|NSOutputStream|NSNetServ|NW|NSHost|NSSocket", ""),
    ("audio and video", r"AV|MP(?!S)|SFSpeech|SK|PHASE|NSSound|NSSpeech|AU|SN", ""), ("Core Image", r"CI", ""), ("Metal", r"MT[LK]|MPS|MLC", ""), ("3D, games, controllers", r"SCN|SK|GK|GC|MDL|GLK|CH", ""), ("Core Data", r"NS(?:Managed|Persistent|Fetch|Entity|Merge|Attribute(?:Desc)|Relationship|Batch|Property(?:Desc|Mapping)|Mapping|Expression(?:Desc)|Atomic|Incremental)", ""),
    ("notifications to the user", r"UN|NSUserNotif", ""), ("iCloud, activities", r"CK|NSUbiq|NSUserActivity|NSMetadata", ""), ("scripting and other programs", r"NSScript|NSAppleEvent|NSAppleScript|OSA|SB|NSWorkspace|NSRunningApp|NSTask|NSXPC|NSConnection|NSDistributed", ""),
    ("people, calendar, photos, places", r"CN|EK|PH|CL|MK|AB|HK|IN", ""), ("sign-in and security", r"LA|AS|SF|NSURLCred|TK", ""), ("machine learning, vision, language", r"VN|ML|NL|SFSpeech", ""), ("cameras, scanners, Bluetooth", r"IC|IOBluetooth|IOUSB|CB|IK", "")]]


@functools.lru_cache(None)
def area(cls, method):
    for n, c, m in AREAS:
        if c.match(cls) or m.search(method): return n
    return "Foundation's values, files, threads" if cls.startswith("NS") else "other frameworks"


def pairs(record, public):
    """{(class that declares it, "-method")} that the app sent, and {(nearest public class, method)} of what no public class declares"""
    known, other, seen = set(), set(), set()
    for c in record.calls:
        if c.kind != "m": continue
        who = c.who.replace("super ", ""); sign, name = "+" if who.startswith("+") else "-", who.lstrip("+")
        if (who, c.name) in seen or name == "nil": continue
        seen.add((who, c.name)); m = sign + c.name
        if home := next((k for k in record.chain(name) if m in public.get(k, ())), None): known.add((home, m))
        else: other.add((record.public(name), m))
    return known, other


def curve(sets, orders=ORDERS, seed=1):
    """The mean number of different things in the first 1, 2, 3... sets"""
    sets, total, rng = [list(s) for s in sets], [0] * len(sets), random.Random(seed)
    for _ in range(orders):
        rng.shuffle(sets); had = set()
        for i, s in enumerate(sets): had.update(s); total[i] += len(had)
    return [t / orders for t in total]


def growth(means):
    """b of a * n^b, fitted over the later half: 0 is saturated, 1 is as many new ones with each app as with the first"""
    some = [(math.log(i + 1), math.log(v)) for i, v in enumerate(means) if i + 1 >= len(means) / 2 and v]
    mx, my = (sum(v) / len(some) for v in zip(*some))
    return sum((x - mx) * (y - my) for x, y in some) / sum((x - mx) ** 2 for x, _ in some)


def survey():
    """{app or "Chromium": (methods it names and doesn't have, functions and Swift names that it takes from the system)}"""
    out = {}
    with tarfile.open(common.DEV / "compat/demand/needs-2026-12-24.tar.xz") as t:
        for m in t:
            if not m.name.endswith(".json"): continue
            a = json.load(t.extractfile(m)); sent = set(a["sent"]) - set(a["own"])
            name = "Chromium" if {"createCredentialRegistrationRequestWithChallenge:name:userID:", "sharedWiFiClient"} <= set(a["sent"]) else a["token"]
            names = {n for libs in (a["hard"], a["weak"]) for some in libs.values() for n in some if not n.startswith(("_OBJC_", "__OBJC_", "__swift_FORCE"))}
            had = out.setdefault(name, (set(), set())); had[0].update(sent); had[1].update(names)
    return out


def carry(public): global PUBLIC; PUBLIC = public


def one(path):
    r = seam.Record(path); return *pairs(r, PUBLIC), {c.name for c in r.calls if c.kind == "m"}, {c.name for c in r.calls if c.kind == "c"}, collections.Counter(c.kind for c in r.calls)


def measure():
    public, sets, others, lists, back, lines = gates.declared(), {}, {}, {}, set(), collections.Counter()
    sent = set()
    jobs = common.seams()
    for (folder, app, _), (mine, private, asked, called, kinds) in zip(jobs, common.spread(one, [p for _, _, p in jobs], carry, (public,))):
        sets[app], others[app] = mine, private; lists[app] = folder; sent |= asked; back |= called; lines.update(kinds)
    touched, private = set().union(*sets.values()), set().union(*others.values())
    count = collections.Counter(p for s in sets.values() for p in s); means = curve(sets.values()); every = {(c, m) for c, ms in public.items() for m in ms}
    order, had, steps = [], set(), []
    for f in lists.values(): order += [f] if f not in order else []
    for f in order:
        new = set().union(*(sets[a] for a in sets if lists[a] == f)); steps.append({"list": f, "apps": sum(v == f for v in lists.values()), "pairs": len(new), "new": len(new - had)}); had |= new
    apps, owners = survey(), collections.defaultdict(set)
    for c, m in every: owners[m[1:]].add(c)
    wants = collections.defaultdict(set)
    for a, (names, _) in apps.items():
        for n in names & owners.keys():
            if n not in sent and n not in back and len(owners[n]) <= OWNERS: wants[n].add(a)
    linked = {n for names, _ in apps.values() for n in names if n in owners and len(owners[n]) <= OWNERS}
    rows, by = [], lambda some: collections.Counter(area(*p) for p in some)
    all_, got = by(every), by(touched); using = collections.Counter(a for s in sets.values() for a in {area(*p) for p in s}); home = lambda n: collections.Counter(area(c, "-" + n) for c in sorted(owners[n])).most_common(1)[0][0]
    gone, asked = collections.defaultdict(list), collections.Counter(home(n) for n in linked)
    for n, who in wants.items(): gone[home(n)].append((len(who), n, "/".join(sorted(owners[n])[:3]), sorted(who)))
    for a in all_: rows.append({"area": a, "public": all_[a], "touched": got[a], "apps_recorded": using[a], "names_linked": asked[a], "names_linked_never_recorded": len(gone[a]), "by_3_apps_or_more": sum(g[0] >= 3 for g in gone[a]),
                               "examples": [{"apps": n, "method": m, "class": c, "some": w[:4]} for n, m, c, w in sorted(gone[a], key=lambda g: (-g[0], g[1]))[:25]]})
    classes = {c for c, _ in touched}
    functions = collections.Counter(n for _, names in apps.values() for n in names if not n.startswith("_$s")); swift = collections.Counter(n for _, names in apps.values() for n in names if n.startswith("_$s"))
    at = sorted({1, 5, 10, 20, 40, 80, 120, 160, len(means)} & set(range(1, len(means) + 1)))
    return {"apps": len(sets), "lines": dict(lines), "public_pairs": len(every), "public_classes": len(public), "touched_pairs": len(touched), "touched_classes": len(classes), "private_or_undeclared_pairs": len(private),
            "curve": {str(n): round(means[n - 1]) for n in at}, "growth": round(growth(means), 3), "seen_in_one_app_only": sum(v == 1 for v in count.values()), "next_app_brings": round(sum(v == 1 for v in count.values()) / len(sets), 1),
            "last_10_apps_bring_each": round((means[-1] - means[-11]) / 10, 1) if len(means) > 11 else None, "lists": steps, "survey_apps": len(apps), "linked_public_names": len(linked), "linked_never_recorded": len(wants),
            "linked_never_recorded_by_3_apps": sum(len(w) >= 3 for w in wants.values()), "functions_linked": len(functions), "functions_linked_by_3_apps": sum(v >= 3 for v in functions.values()), "swift_names_linked": len(swift),
            "swift_names_linked_by_3_apps": sum(v >= 3 for v in swift.values()), "function_calls_recorded": lines["f"], "swift_calls_recorded": lines["w"], "areas": sorted(rows, key=lambda r: -r["by_3_apps_or_more"]),
            "_touched": sorted((count[p], *p) for p in touched)}


def main(args):
    d = measure(); touched = d.pop("_touched")
    if "--json" in args:
        to = Path(args[args.index("--json") + 1]); d = {"about": "api_coverage.py: what the recordings of macOS ever touched of the public Objective-C interface; see its head for the words", **d}
        to.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n"); print(to, to.stat().st_size, "bytes"); return
    if args:
        r = next((r for r in d["areas"] if r["area"].startswith(" ".join(args))), None) or sys.exit("areas: " + ", ".join(r["area"] for r in d["areas"]))
        print(f"{r['area']}: {r['touched']} of {r['public']} public methods touched, by {r['apps_recorded']} of {d['apps']} apps")
        for n, c, m in sorted(touched, key=lambda t: (-t[0], t[1:])):
            if area(c, m) == r["area"]: print(f"  {n:4} recorded apps  {m[0]}[{c} {m[1:]}]")
        print("linked by surveyed apps, in no recording:"); 
        for e in r["examples"]: print(f"  {e['apps']:4} apps  {e['method']}  ({e['class']})  {' '.join(e['some'])}")
        return
    print(f"{d['apps']} recorded apps, {d['lines'].get('m', 0)} messages; {d['touched_pairs']} of {d['public_pairs']} public methods ever sent ({100 * d['touched_pairs'] / d['public_pairs']:.1f} %), {d['touched_classes']} of {d['public_classes']} classes; besides {d['private_or_undeclared_pairs']} that no public class declares")
    print("public methods seen after so many apps: " + ", ".join(f"{n}: {v}" for n, v in d["curve"].items()) + f"; growth n^{d['growth']}; the last 10 apps brought {d['last_10_apps_bring_each']} each, the next one brings about {d['next_app_brings']}")
    print("by list: " + "; ".join(f"{s['list']} {s['apps']} apps {s['pairs']} pairs, {s['new']} new" for s in d["lists"]))
    print(f"functions: {d['functions_linked']} C names ({d['functions_linked_by_3_apps']} by 3 apps or more) and {d['swift_names_linked']} Swift names ({d['swift_names_linked_by_3_apps']}) are linked by {d['survey_apps']} surveyed apps; calls of them in the recordings: {d['function_calls_recorded']} and {d['swift_calls_recorded']}")
    print(f"methods linked by surveyed apps: {d['linked_public_names']} public names, {d['linked_never_recorded']} never recorded, {d['linked_never_recorded_by_3_apps']} of them linked by 3 apps or more\n")
    print(f"{'area':38} {'public':>6} {'touched':>7} {'%':>5} {'apps':>5} {'linked':>6} {'unseen':>6} {'3+ apps':>7}  most linked, never recorded")
    for r in d["areas"]: print(f"{r['area']:38} {r['public']:6} {r['touched']:7} {100 * r['touched'] / r['public']:5.1f} {r['apps_recorded']:5} {r['names_linked']:6} {r['names_linked_never_recorded']:6} {r['by_3_apps_or_more']:7}  " + ", ".join(f"{e['method']} ({e['apps']})" for e in r["examples"][:3]))


if __name__ == "__main__": main(sys.argv[1:])

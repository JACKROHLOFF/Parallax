#!/usr/bin/env python3
"""play.py [WORD...]: recorded apps play on Darling's code, without the app. farm/reference/seam-* holds what crossed the border between 527 open apps and genuine macOS 27.3.1: every message with its arguments and answer, and every call of the system into
the app. player.m says to Darling's frameworks (bare/, a plain Linux process) what the app said, and this lays the answers and the callbacks beside macOS's. No program of a stranger is run, only the lines of its recording. In env.sh's setting (". ../bare/env.sh").

  python3 play.py drawbot          one app: what is asked, right, called back; SHOW=30 lines of what differs
  python3 play.py                  all of the work part; WORK/player/APP.json each, WORK/player/causes.tsv: what is wrong in most apps
  RESUME=1 ...                     goes on with a run that was cut off (what was played with this player.o stays)
  PART=far python3 play.py         the part that no repair may be made from: numbers only
The apps are cut once by their names (part()): 60 % work, 25 % far, 15 % sealed. The lists that farm/reference/BLIND names stay closed.

Numbers for an app: asked (messages that could be sent, of all on the app's main thread until its first restart), same (answers that mean the same as macOS's), came (callbacks of macOS that Darling made inside the same message), order (of those, in macOS's order),
extra (callbacks that macOS didn't make there). A message whose receiver or argument can't be had is counted as not asked and never as right."""
import collections, hashlib, json, lzma, os, plistlib, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[1]; BARE = HERE.parent / "bare"; TREE, WORK = os.environ["TREE"], os.environ["WORK"]; HOME = Path(WORK, "player"); HOME.mkdir(exist_ok=True); sys.path[:0] = [str(DEV / "seam"), str(BARE)]
import seam, world  # noqa: E402

LIMIT, RESTARTS = os.environ.get("PLAY_LIMIT", "10"), int(os.environ.get("RESTARTS", 40)); CLOSED = set(re.sub("#.*", "", (DEV / "farm/reference/BLIND").read_text()).split())


def part(app):
    n = int(hashlib.md5(("player " + app).encode()).hexdigest()[:8], 16) % 100
    return "work" if n < 60 else "far" if n < 85 else "sealed"


def numbered(path):
    """Does this recording say which object is which? The recorder does so since the middle of December; the older ones can only be read."""
    with lzma.open(path) as f: return b"\2" in f.read(60000)


def recordings(): return {f.name.split(".")[0]: f for d in sorted((DEV / "farm/reference").glob("seam-*")) if d.name.split("-")[-1] not in CLOSED for f in sorted(d.glob("*.txt.xz"))}


def build():
    """The player, with seam.m's own way of writing a value down and every protocol of the headers (for the types of what an app may implement)."""
    out = HOME / "player.o"; seam_m = DEV / "seam/seam.m"
    if out.exists() and out.stat().st_mtime > max((HERE / "player.m").stat().st_mtime, seam_m.stat().st_mtime): return out
    s = seam_m.read_text(); a = s.index("// ---- which classes are real"); b = s.index("// ---- where the values lie ----"); c = s.index("static const char *put_value(Text *t, const char *type, const void *at, int deep) {"); d = s.index("static CFHashCode hash_text")
    (HOME / "text.inc").write_text(s[a:b] + s[c:d]); names = set()
    for h in [*Path(TREE, "src/external/cocotron/AppKit/include/AppKit").glob("*.h"), *Path(TREE, "src/external/foundation/include/Foundation").glob("*.h")]: names |= set(re.findall(r"^@protocol +(\w+)[^;\n]*$", h.read_text(errors="replace"), re.M))
    def lines(ns): return f"static Protocol *protocols[{len(ns) + 1}]; static void fillProtocols(void) {{ int n = 0;\n" + "".join(f"protocols[n++] = @protocol({n});\n" for n in sorted(ns)) + "}\n"
    while True:
        (HOME / "protocols.inc").write_text(lines(names)); r = subprocess.run(["bash", BARE / "guest.sh", HERE / "player.m", out, f"-I{HOME}"], capture_output=True, text=True, errors="replace"); unknown = set(re.findall(r"cannot find protocol declaration for '(\w+)'", r.stderr))
        if not r.returncode: return out
        if not unknown & names: sys.exit(r.stderr[:3000])
        names -= unknown


W = re.compile("\2[0-9a-f]+")


def headers():
    """The classes that have a name in the SDK: every other one is a private matter of whoever made it."""
    keep = HOME / "classes.txt"
    if not keep.exists(): keep.write_text("\n".join(sorted(set(re.findall(r"^@interface\s+(\w+)\s*[:<\n{]", subprocess.run("grep -rhE '^@interface +[A-Za-z_]+' --include=*.h src/external/cocotron src/external/foundation/include src/external/corefoundation/include src/frameworks 2>/dev/null | grep -v private", shell=True, cwd=TREE, capture_output=True, text=True, errors="replace").stdout, re.M)) - {"NSColor_catalog", "NSCTFont"})))
    return set(keep.read_text().split())


PUBLIC = headers()


def value(text):
    """A property list's value from the recording's text: a whole string, a number, yes or no"""
    b = W.sub("", text or ""); return m[1] if (m := re.fullmatch(r'"((?:[^"\\]|\\.)*)"', b)) else True if b == "@true" else False if b == "@false" else int(b[1:]) if re.fullmatch(r"@-?\d+", b) else None


class Play:
    """A recording as a tree of messages and callbacks on the main thread of its first run."""
    def __init__(self, path):
        self.kinds, self.events, stack, open_, runs = {}, [], [], {}, 0; self.top = []
        for line in lzma.open(path).read().decode("utf-8", "replace").split("\n"):
            p = line.split("\t"); k = p[0]
            if k == "R":
                runs += 1
                if runs > 1: break
            elif k == "K" and len(p) > 1: self.kinds[p[1]] = p[1:]
            elif k in "mc" and len(p) > 5 and p[2] == "M":
                own = p[5 + 1].startswith("self ") if k == "m" and len(p) > 6 else False; who, _, number = (p[4] if k == "m" else p[4] + p[3][1:]).partition("\2"); sup = who.startswith("super "); e = {"k": k, "n": len(self.events), "who": number, "super": sup, "cls": who[6:] if sup else who, "sel": p[5], "self": p[6][5:] if own else "", "args": p[7 if own else 6:], "back": None, "kids": [], "up": stack[-1] if stack else None}
                if who == "nil": continue  # a message to nobody: it has no answer of its own
                (stack[-1]["kids"] if stack else self.top).append(e); self.events.append(e); stack.append(e); open_[p[1]] = e
            elif k == "=" and p[1] in open_:
                e = open_.pop(p[1]); e["back"] = "\t".join(p[2:3])
                while stack and stack.pop() is not e: pass

    def public(self, name):
        for k in self.kinds.get(name, [name]):
            if k in PUBLIC or ("." in k or k.startswith("_Tt")) and not k.startswith(("..", "Swift.", "Foundation.", "AppKit.", "SwiftUI.", "_TtCs", "_TtGC7SwiftUI")): return k
        return seam.Record.public(self, name)
    def system(self, name):
        """The nearest class of macOS's that the app's object is one of: whose code answers."""
        return next((k for k in self.kinds.get(name, [name]) if k in PUBLIC), name)
    def chain(self, name): return self.kinds.get(name, [name])

    def bundle(self, app):
        """What the recording says of the app's own bundle: its path in the guest, with an Info.plist of the entries that the app asked for. Nothing of the app itself is there."""
        info, path = {}, None
        for e in self.events:
            if e["k"] != "m" or not e["back"]: continue
            b = W.sub("", e["back"])
            if m := re.match(r'"(/Applications/[^"]*?\.app)(?=[/"])', b) or re.match(r'url "file://(/Applications/[^"]*?\.app)(?=[/"])', b): path = path or m[1].replace("%20", " ")
            v = value(b)
            if e["sel"] == "bundleIdentifier" and v: info.setdefault("CFBundleIdentifier", v)
            elif e["sel"] == "objectForInfoDictionaryKey:" and v is not None and (m := re.match(r'"(\w+)"', W.sub("", e["args"][0]))): info.setdefault(m[1], v)
        name = os.path.basename(path)[:-4] if path else app; info.setdefault("CFBundleName", name); info["CFBundleExecutable"] = name; info.setdefault("CFBundlePackageType", "APPL"); home = f"{path or '/Applications/' + app + '.app'}/Contents"; info.setdefault("NSPrincipalClass", "NSApplication")
        lists = {m[1] for e in self.events if e["sel"] in ("infoDictionary", "localizedInfoDictionary") and e["back"] and (m := re.search("\2([0-9a-f]+)$", e["back"]))}
        for e in self.events:
            if e["who"] in lists and e["sel"] in ("objectForKey:", "objectForKeyedSubscript:", "valueForKey:") and (v := value(e["back"])) is not None and (m := re.match(r'"(\w+)"', W.sub("", e["args"][0]))): info.setdefault(m[1], v)
        self.id = info.get("CFBundleIdentifier", name); os.makedirs(f"{WORK}/root{home}/MacOS", exist_ok=True); os.makedirs(f"{WORK}/root{home}/Resources", exist_ok=True); plistlib.dump(info, open(f"{WORK}/root{home}/Info.plist", "wb")); return world.program(f"{home}/MacOS/{name}", [HOME / "player.o"])

    def home(self, at):
        """A new home for each play, with the settings that the app found on the Mac (its first look at each, if it hadn't set it itself). What macOS brings along stays Darling's to answer."""
        shutil.rmtree(at, ignore_errors=True); prefs = {}; seen = set()
        for e in self.events:
            if e["k"] != "m" or not e["args"] or not e["cls"].endswith("UserDefaults"): continue
            m = re.match(r'"([^"]+)"', W.sub("", e["args"][-1])); key = m and m[1]
            if not key or key in seen: continue
            seen.add(key); b = W.sub("", e["back"] or "")
            if key.startswith(("NS", "Apple", "AK", "com.apple")) or not e["sel"].endswith("ForKey:") or e["sel"].startswith(("set", "remove")): continue
            v = (True if b == "1" else None) if e["sel"] == "boolForKey:" else int(b) if e["sel"] == "integerForKey:" and re.fullmatch(r"-?\d+", b) and b != "0" else float(b) if e["sel"] in ("doubleForKey:", "floatForKey:") and re.fullmatch(r"-?[\d.]+", b) and float(b) else value(b) if e["sel"] in ("objectForKey:", "stringForKey:", "valueForKey:") else None
            if v is not None: prefs[key] = v
        os.makedirs(f"{at}/Library/Preferences", exist_ok=True); os.makedirs(f"{at}/Library/Application Support", exist_ok=True); os.makedirs(f"{at}/Library/Caches", exist_ok=True); os.makedirs(f"{at}/Documents", exist_ok=True); os.makedirs(f"{at}/Desktop", exist_ok=True); plistlib.dump(prefs, open(f"{at}/Library/Preferences/{self.id}.plist", "wb")); looked = set()
        for e in self.events:
            if e["k"] == "m" and e["sel"] in ("fileExistsAtPath:", "fileExistsAtPath:isDirectory:", "isReadableFileAtPath:", "isWritableFileAtPath:") and (m := re.match(r'"~/([^"]*)"', W.sub("", e["args"][0]))) and m[1] not in looked:
                looked.add(m[1]); f = Path(at, m[1])
                if (e["back"] or "") == "1" and ".." not in f.parts and not f.exists():
                    [q.unlink() for q in f.parents if q.is_file()]; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b"") if f.suffix else f.mkdir()

    def script(self, to, home="~"):
        own = {e["cls"].lstrip("+-") for e in self.events if e["k"] == "c"} | {m[1] for e in self.events if e["sel"].startswith("init") and e["back"] and (m := re.match(r"<((?:_TtG?C|[\w$]+\.)[^\2>]+)", e["back"])) and not m[1].startswith(("Swift.", "_TtCs", "_TtGCs"))} | {m[1] for e in self.events if e["super"] and e["back"] and (m := re.match(r"<([^\2>]+)", e["back"]))}
        with open(to, "w", encoding="utf-8") as f:
            for c in sorted(own): f.write("\t".join(["k", *self.kinds.get(c, [c, "NSObject"])]) + "\n")
            def put(e):
                cls = e["cls"]
                if e["k"] == "m" and not e["super"] and cls[0] != "+" and cls not in own and e["sel"].startswith("init"): cls = self.public(cls)
                f.write("\t".join([e["k"], str(e["n"]), e["who"] or "0", str(int(e["super"])), cls, e["sel"], e["self"], e["back"] or "void", *e["args"]]).replace("\n", " ").replace('"~/', f'"{home}/').replace('"~"', f'"{home}"').replace("file://~/", f"file://{home}/") + "\n")
                for x in e["kids"]: put(x)
                f.write(".\n")
            sys.setrecursionlimit(100000)
            for e in self.top: put(e)


LOOSE = {"allKeys", "allValues", "allObjects", "anyObject", "nextObject"}  # in no order
OUTSIDE = {"timeIntervalSince1970", "timeIntervalSinceReferenceDate", "timeIntervalSinceNow", "timeIntervalSinceDate:", "timestamp", "systemUptime", "environment", "arguments", "processIdentifier", "globallyUniqueString", "UUIDString", "operatingSystemVersion", "operatingSystemVersionString", "physicalMemory", "processorCount", "activeProcessorCount", "hostName", "infoDictionary", "localizedInfoDictionary",
           "pathForResource:ofType:", "URLForResource:withExtension:", "pathForResource:ofType:inDirectory:", "resourcePath", "windowNumber", "thermalState", "hash", "screens", "mainScreen", "frame:", "locationInWindow", "mouseLocation", "globalMonitor", "bytes", "UTF8String", "currentRunLoop", "contentsAtPath:", "localizedName", "deviceDescription", "isMultiThreaded", "openURL:", "attributesOfItemAtPath:error:", "contentsOfDirectoryAtPath:error:"}  # the clock, the machine, the app's own files


APPLE = {f"com.apple.{x}" for x in ("AppKit", "Foundation", "CoreFoundation", "CoreGraphics", "CoreText")}


def outside(e, net):
    """An answer that rests on what lies around the app and not on Darling's code: the clock, the machine, the network, files that the player doesn't have."""
    back = e["back"] or ""; first = W.sub("", e["args"][0]) if e["args"] else ""
    return e["sel"] in OUTSIDE or e["cls"].lstrip("+").startswith("Swift.") or e["who"] and e["who"] in net or "NSURLErrorDomain" in back or back[:4] != "void" and any(a.startswith("date") for a in e["args"]) or e["sel"] == "imageNamed:" and not first.startswith('"NS') and back != "nil" or e["sel"] == "bundleWithIdentifier:" and first.strip('"') not in APPLE


def longest(xs):
    """How many of these stand in rising order"""
    import bisect; t = []
    for x in xs: i = bisect.bisect_left(t, x); t[i:i + 1] = [x]
    return len(t)


def one(app, path, keep=False):
    if os.environ.get("RESUME") and (o := HOME / f"{app}.json").exists() and o.stat().st_mtime > (HOME / "player.o").stat().st_mtime: return json.loads(o.read_text())  # an earlier run was cut off
    p = Play(path); script = HOME / f"{app}.play"; house = "/Users/" + re.sub(r"\W", "", app); p.script(script, house); program = p.bundle(app); known = HOME / f"{app}.skip"; skip, said, t0, ended = json.loads(known.read_text()) if known.exists() and "FRESH" not in os.environ else [], [], time.time(), "end"; env = {k: v for k, v in os.environ.items()}; env = {k: env[k] for k in env if k.startswith("BARE_") or k == "PATH"}; env.update(HOME=house, PLAY_LIMIT=LIMIT, PLAY=str(script), BARE_SCREEN="1728x1117x2")
    if os.environ.get("REPLAY") == "0" and (kept := HOME / f"{app}.said.xz").exists(): ended, skip, *said = lzma.open(kept, "rt").read().split("\n"); skip = json.loads(skip); return tally(p, app, said, skip, ended, 0)
    for turn in range(RESTARTS):
        if time.time() - t0 > 25: ended = "out of time"; break
        env["SKIP"] = ",".join(map(str, skip)); p.home(f"{WORK}/root{house}")
        try: r = subprocess.run([program], capture_output=True, env=env, cwd="/", timeout=float(LIMIT) + 10, stdin=subprocess.DEVNULL); said = r.stdout.decode("utf-8", "replace").split("\n"); err = r.stderr.decode("utf-8", "replace")
        except subprocess.TimeoutExpired as e: said = (e.stdout or b"").decode("utf-8", "replace").split("\n"); err = "no end"
        if any(l in ("end", "limit") for l in said[-3:]): ended = next(l for l in reversed(said) if l); break
        at = [int(l[1:]) for l in said if re.fullmatch(r"@\d+", l)]
        if not at or at[-1] in skip: ended = "stuck: " + " < ".join(err.strip().splitlines()[-6:])[:300]; break
        skip.append(at[-1]); ended = "too many ends"
    known.write_text(json.dumps(skip))  # the next play need not find them again (FRESH=1: it does)
    script.unlink() if not keep else (HOME / f"{app}.said").write_text("\n".join(said)); said = [l.replace(house, "~") for l in said]
    with lzma.open(HOME / f"{app}.said.xz", "wt", preset=1) as f: f.write("\n".join([ended, json.dumps(skip), *said]))
    shutil.rmtree(f"{WORK}/root{house}", ignore_errors=True); return tally(p, app, said, skip, ended, round(time.time() - t0, 1))


def tally(p, app, said, skip, ended, seconds):
    """What was said, laid beside the recording. REPLAY=0 does only this, on what the last play said."""
    ours = type("Ours", (), {"kinds": {}, "public": Play.public, "chain": Play.chain})(); got, state, extra, order, why, empty = {}, {}, [], [], {}, set()
    for l in said:
        if l[:2] == "a ": n, _, a = l[2:].partition(" "); got[int(n)] = a
        elif l[:2] == "- ": n, _, a = l[2:].partition(" "); why[int(n)] = a
        elif l[:2] == "s ": empty.add(int(l[2:]))
        elif l[:2] in ("c ", "l ", "u "): state[int(l[2:])] = l[0]; order += [int(l[2:])] * (l[0] == "c")
        elif l[:2] == "x ": extra.append(l[2:].split(" "))
        elif l[:2] == "K\t": k = l.split("\t"); ours.kinds[k[1]] = k[1:]
    out = {"app": app, "messages": sum(e["k"] == "m" for e in p.events), "callbacks": sum(e["k"] == "c" for e in p.events), "ended": ended, "skipped": skip, "seconds": seconds, "asked": 0, "same": 0, "wrong": [], "missing": [], "extra": [], "came": 0, "could": 0, "stand-ins": len(empty), "not": dict(collections.Counter(re.sub(r"(no class) .*", r"\1", w) for w in why.values()))}
    net = {m[1] for e in p.events if e["back"] and "NSURLErrorDomain" in e["back"] and (m := re.search("\2([0-9a-f]+)$", e["back"]))}
    for e in p.events:
        n = e["n"]
        if e["k"] == "m":
            if n in got and n not in empty and not outside(e, net):
                a, b = W.sub("", e["back"] or "void").replace("a new ", "<", 1), W.sub("", got[n]); up = e["up"]; a += ">" * (a[:1] == "<" and a[-1:] != ">")
                if "?" in (a, b) or "(?)" in a: continue
                out["asked"] += 1
                if seam.same(a, b, p, ours) or e["sel"] in LOOSE and a[:6] == b[:6] or a.startswith("raises") and b.startswith("raises"): out["same"] += 1
                else: out["wrong"].append([n, p.system(e["cls"].lstrip("+")), ("+" if e["cls"][0] == "+" else "-") + e["sel"], a[:200], b[:200], [W.sub("", x)[:80] for x in e["args"]]])
        else:
            s = state.get(n); up = e["up"]
            if up is None or s == "u" or s is None or up["n"] in empty and s != "c": continue
            out["could"] += 1
            if s == "c": out["came"] += 1
            else: out["missing"].append([n, W.sub("", e["cls"]), e["sel"], p.system(up["cls"].lstrip("+")) if up else "", up["sel"] if up else ""])
    out["own"] = sum(1 for e in p.events if e["k"] == "c" and e["up"] is None and state.get(e["n"]) == "c"); out["alone"] = sum(1 for e in p.events if e["k"] == "c" and e["up"] is None and e["n"] in state); out["order"] = longest(order)
    byn = {e["n"]: e for e in p.events}
    for c, q, n, *_ in extra: up = byn.get(int(n)); out["extra"].append([p.public(c), q, p.system(up["cls"].lstrip("+")) if up else "start", up["sel"] if up else ""])
    (HOME / f"{app}.json").write_text(json.dumps(out)); return out


def show(o, most=30):
    print(f"{o['app']}: {o['messages']} messages, {o['asked']} asked, {o['same']} the same ({100 * o['same'] / max(o['asked'], 1):.0f} %); callbacks inside a message: {o['came']} of {o['could']} came, {o['order']} in order; by themselves {o['own']} of {o['alone']}; {len(o['extra'])} that macOS didn't make; {o['ended']}, {len(o['skipped'])} ends, {o['seconds']} s; not asked: {o['not']}, to stand-ins {o['stand-ins']}")
    for w in o["wrong"][:most]: print(f"  {w[0]} [{w[1]} {w[2]}] {' '.join(w[5])[:70]}: macOS {w[3][:90]} | here {w[4][:90]}")
    for m in o["missing"][:most]: print(f"  not called: {m[1]} {m[2]} in [{m[3]} {m[4]}]")


def causes(all_):
    wrong, miss, extra = (collections.defaultdict(set) for _ in range(3)); sample = {}
    for o in all_:
        for n, c, s, a, b, args in o["wrong"]: k = (c, s); wrong[k].add(o["app"]); sample.setdefault(k, (a, b))
        for n, c, s, uc, us in o["missing"]: miss[s, uc, us].add(o["app"])
        for c, s, uc, us in o["extra"]: extra[s, uc, us].add(o["app"])
    rows = [("wrong answer", len(v), f"[{k[0]} {k[1]}]", sample[k][0][:80], sample[k][1][:80], " ".join(sorted(v)[:6])) for k, v in wrong.items()] + [("not called", len(v), f"{k[0]} in [{k[1]} {k[2]}]", "", "", " ".join(sorted(v)[:6])) for k, v in miss.items()] + [("called too often", len(v), f"{k[0]} in [{k[1]} {k[2]}]", "", "", " ".join(sorted(v)[:6])) for k, v in extra.items()]
    rows.sort(key=lambda r: (-r[1], r[2])); return rows


if __name__ == "__main__":
    t0 = time.time(); build(); words = sys.argv[1:]; which = os.environ.get("PART", "work"); jobs = [(a, f) for a, f in recordings().items() if (part(a) == which or words and part(a) == "work") and (not words or a in words) and numbered(f)]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", os.cpu_count() + 1))) as pool: all_ = list(pool.map(lambda j: one(*j, keep=bool(words)), jobs))
    if words:
        for x in all_: show(x, int(os.environ.get("SHOW", 30)))
        sys.exit()
    s = lambda k: sum(x[k] for x in all_); played = [x for x in all_ if x["asked"] > 20]
    print(f"{which}: {len(all_)} apps, {s('messages')} messages, {s('asked')} asked ({100 * s('asked') / max(s('messages'), 1):.1f} %), {s('same')} answers the same ({100 * s('same') / max(s('asked'), 1):.2f} %); callbacks inside a message {s('came')} of {s('could')} ({100 * s('came') / max(s('could'), 1):.1f} %), by themselves {s('own')} of {s('alone')}; {sum(len(x['extra']) for x in all_)} that macOS didn't make; {sum(x['ended'] == 'end' for x in all_)} plays to the end; {time.time() - t0:.0f} s")
    if which == "work":
        rows = causes(all_); Path(HOME, "causes.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in rows))
        for r in rows[:int(os.environ.get("SHOW", 25))]: print(f"  {r[1]:4} apps  {r[0]}: {r[2]}" + (f": macOS {r[3]} | here {r[4]}" if r[3] else ""))

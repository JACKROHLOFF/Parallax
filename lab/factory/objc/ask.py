"""ask.py mac|here FRAMEWORK...: asks every public class of a framework how it can be made, what it then says, what setting, copying, archiving and comparing do, and what its methods give and tell.

  mac    genuine macOS (the lab's own macOS machine, mac-host/mac up ask) answers; the answers stay for ever in learned/FRAMEWORK.jsonl.xz, one line for each session, with everything that was given.
         In two rounds: first the ways of making one, then, with a way that gave one, all the rest. Everything is asked twice, and what was not the same both times is left out ("varies").
  here   Darling is asked exactly what macOS was asked (no Mac needed) and held against it: LAB/factory/objc/FRAMEWORK/here.jsonl, and how many answers are the same
  fresh  macOS answers whole histories that are drawn at random (made in some way, then setters and methods in any order), kept apart in learned/fresh. No rule is made from them: RECORDING=learned/fresh ask.py here measures how often
         Darling is right about things that nobody prepared it for
  show CLASS [WORD]   what macOS said of a class"""
import collections, hashlib, json, lzma, os, re, shlex, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
LEARNED = HERE / (os.environ.get("RECORDING") or "learned")  # RECORDING=learned/fresh: the histories that no rule was made from
# what ends a program, waits for ever, belongs to memory management, or says nothing of a class
NO_CALL = re.compile(r"^(retain|release|autorelease|retainCount|dealloc|finalize|zone|alloc|allocWithZone:|new|copy|mutableCopy|copyWithZone:|mutableCopyWithZone:|class|superclass|self|load|initialize|hash|isEqual:|isProxy|description|debugDescription|_.*|init.*|encodeWithCoder:|exit.*|abort.*|terminate.*"
                     r"|run|runModal.*|sleep.*|.*[wW]aitUntil.*|performSelector.*|methodForSelector:|instanceMethod.*|forward.*|doesNotRecognizeSelector:|methodSignatureForSelector:|instancesRespond.*|conformsToProtocol:|respondsToSelector:|poseAs.*|supportsSecureCoding|classFallbacks.*|resolve.*Method:|cancelPreviousPerform.*|observeValue.*|awakeFrom.*|version|setVersion:"
                     r"|(will|did)(Change|Access)Value.*|(add|remove)Observer.*|valueForKey.*|setValue:for.*|mutable\w+ValueFor.*|validateValue.*|dictionaryWithValuesForKeys:|setValuesForKeys.*|setNilValue.*|automaticallyNotifies.*|keyPathsForValues.*|observationInfo|setObservationInfo:|scripting\w*|setScripting.*|indicesOfObjectsBy.*|objectSpecifier|toOneRelationshipKeys|toManyRelationshipKeys|attributeKeys|classCode|className|classForCoder|classForArchiver|classForKeyed.*|replacementObject.*|autoContentAccessingProxy|exposedBindings|bind:.*|unbind:.*|infoForBinding:|optionDescriptions.*|valueClassFor.*)$")
ROOTS = {"NSObject", "NSResponder", "NSView", "NSControl", "NSWindow", "NSPanel", "NSViewController", "NSWindowController", "NSDocument", "NSCell", "CALayer", "NSOperation", "NSFormatter", "NSProxy", "NSManagedObject", "NSExtensionContext", "UIView", "UIViewController", "UIResponder"}
SETTLED = {"Foundation", "AppKit", "System"}  # their classes are told by probe.m in its own words, not getter by getter, where another framework is asked


class Asker:
    def __init__(self, interface, framework, works=None):
        from values import Values
        self.i, self.framework = interface, framework
        self.v = Values(interface, works)
        self.classes = [n for n, c in interface.classes.items() if c["by"] == framework and not c.get("bad") and "adds" not in c]
        self.classes += interface.additions(framework) + [n for n, c in interface.classes.items() if c.get("own") and c["by"] == framework]
        self.sessions = []

    def add(self, cls, q, m, steps, v=0, most=None):
        steps = [y for x in steps for y in (x["all"] if "all" in x else [x])]
        self.sessions.append({"id": len(self.sessions), "c": cls, "q": q, "m": m, **({"v": v} if v else {}), **({"most": most} if most else {}), "steps": steps})

    # ---- what a class has

    def members(self, cls):
        """What a class and those above it in the same framework declare, with what the protocols it takes up ask for"""
        out = {}
        if self.i.classes[cls].get("own"): cls = self.i.classes[cls]["adds"]
        for c in self.i.above(cls):
            if c != cls and (c in ROOTS or self.i.classes[c]["by"] != self.i.classes[cls]["by"]): break
            for m in self.i.classes[c]["has"]: out.setdefault((m["k"], m["n"]), m)
            for p in self.i.classes[c]["of"]:
                for q in self.i.adopted(p):
                    if self.i.protocols[q]["by"] in SETTLED: continue
                    for m in self.i.protocols[q]["has"]:
                        if not m.get("opt"): out.setdefault((m["k"], m["n"]), m)
        return [m for m in out.values() if not m.get("bad")]

    def one(self, cls, slot="a"):
        """The steps that give one of a class that another framework has, to try what this one adds to it; None if nobody knows how"""
        from values import Unknown
        try: x = self.v.value(self.i.classes[cls]["adds"] + " *")
        except Unknown: return None
        if isinstance(x, dict) and isinstance(x.get("on"), str): return [{"do": "new" if x.get("make") else "call", "on": x["on"], "sel": x["sel"], "args": x["args"], "as": slot}, *({"do": "call", "on": slot, "sel": s, "args": a} for s, a in x.get("then", []))]
        return [{"do": "value", "spec": x, "as": slot}]

    def names(self, cls):
        from interface import getter
        out = []
        for m in self.members(cls):
            n = getter(m) if m["k"] == "p" else m["n"]
            if m["k"] == "p" and "class" in m["is"] or m["k"] == "+" or m["k"] == "-" and (m["args"] or self.i.code(m["t"]) == "v"): continue
            if not NO_CALL.match(n) and n not in out: out.append(n)
        return out

    def head(self, app=True):
        """The first line of a file: what to load, which class names are public, and the getters by which an object is told"""
        near, todo = {}, list(self.classes)
        for _ in range(3):
            more = []
            for c in todo:
                if c in near or self.i.classes[c]["by"] in SETTLED - {self.framework}: continue
                near[c] = self.names(c)
                for m in self.members(c):
                    more += [x for x in re.findall(r"\w+", self.i.real(m["t"])) if x in self.i.classes and x not in near]
            todo = more
        libs = [f"/System/Library/Frameworks/{w}.framework/{w}" for w in dict.fromkeys(["AppKit", *(["CoreLocation"] if "CLPlacemark" in json.dumps(near) else []), self.framework])]
        return {"load": libs, "app": 1, "public": sorted(c for c in self.i.classes if "+" not in c), "getters": near, **({"deep": 1} if self.framework in SETTLED else {})}

    # ---- the first round

    def first(self):
        from values import Unknown
        for cls in self.classes:
            has, on = self.members(cls), self.i.classes[cls].get("adds", cls)
            sels = [x for m in has for x in ([m["k"] + m["n"]] if m["k"] in "+-" else [("+" if "class" in m["is"] else "-") + s for s in self.pair(m)])]
            self.add(cls, "has", "", [{"do": "has", "on": on, "sels": sels, "of": self.i.classes[cls]["of"]}])
            makers = self.v.makers(cls)
            if on == cls and not any(m["n"] == "init" for _, m in makers): makers.append(("-", {"n": "init", "args": [], "t": "id"}))
            for sign, m in makers: self.make(cls, sign, m)
            for m in has:
                if m["k"] == "p" and "class" in m["is"]: self.add(cls, "class", "+" + self.pair(m)[0], [{"do": "call", "on": on, "sel": self.pair(m)[0], "as": "a"}, {"do": "call", "on": on, "sel": self.pair(m)[0], "as": "b"}])
                elif m["k"] == "+" and not NO_CALL.match(m["n"]) and not m.get("open") and not any(x is m for _, x in makers):
                    for v in range(2 if m["args"] else 1):
                        try: args = self.v.args(m, v)
                        except Unknown: break
                        self.add(cls, "class", "+" + m["n"], [{"do": "call", "on": on, "sel": m["n"], "args": args, "as": "a"}, *self.wait(args)], v)
        for x in self.constants(): self.sessions.append({"id": len(self.sessions), **x})
        return self.sessions

    def pair(self, p):
        from interface import getter, setter
        return [x for x in (getter(p), setter(p)) if x]

    def wait(self, args):
        n = json.dumps(args).count('{"block":')
        return [{"do": "wait", "for": n, "most": 2}] if n else []

    def make(self, cls, sign, m):
        from values import Unknown
        def one(args, q, v=0):
            self.add(cls, q, sign + m["n"], [{"do": "new" if sign == "-" else "call", "on": self.i.classes[cls].get("adds", cls), "sel": m["n"], "args": args, "as": "a"}, *self.wait(args), {"do": "look", "on": "a", "names": cls}], v)
        given = []
        for v in range(2 if m["args"] else 1):
            try: given.append(self.v.args(m, v))
            except Unknown: return
            one(given[-1], "make", v)
        if sign == "+" and not m["args"]: self.add(cls, "make again", sign + m["n"], [{"do": "call", "on": self.i.classes[cls].get("adds", cls), "sel": m["n"], "as": x} for x in "ab"] + [{"do": "same", "on": "a", "with": "b"}])  # always the same one?
        for k, (t, n) in enumerate(m["args"]):
            code, args = self.i.code(t), given[0]
            if code == "@" and args[k] is not None: one([*args[:k], None, *args[k + 1:]], "make nil", k)
            elif r := re.match(r"enum (\w+)$", self.i.real(t)):
                some = list(dict.fromkeys(int(x[1]) for x in (self.i.enums.get(r[1]) or {"has": []})["has"] if x[2] != ""))
                for x in some[:24]:
                    if x not in (given[0][k], given[1][k]): one([*args[:k], x, *args[k + 1:]], "make case", k)
            elif code == "B": one([*args[:k], False, *args[k + 1:]], "make case", k)
            elif code in "qQiIsScCdf" and len(code) == 1:
                for x in (0, -1): one([*args[:k], x, *args[k + 1:]], "make case", k)

    def constants(self):
        some = [[n, self.i.code(x["t"])] for n, x in self.i.vars.items() if x["by"] == self.framework and not x.get("bad")]
        return [{"c": "", "q": "const", "m": "", "steps": [{"do": "const", "names": some[k:k + 40]}]} for k in range(0, len(some), 40)]

    # ---- the second round, with one that could be made

    def second(self, before=()):
        from interface import getter, setter
        from values import Unknown
        fell = {(s["c"], s["m"]) for s in before if s["q"] == "make" and s.get("end")} - {(s["c"], s["m"]) for s in before if s["q"] == "make" and not s.get("end") and s["said"] and "c" in (s["said"][0] or {})}
        for cls in self.classes:
            for sign, m in self.v.makers(cls):
                if (cls, sign + m["n"]) in fell and m["args"]: self.make(cls, sign, m)
        for cls in self.classes:
            adds = "adds" in self.i.classes[cls]
            if adds and not (begin := self.one(cls)) or not adds and not self.v.works.get(cls): continue
            has, how = self.members(cls), {"args": []} if adds else self.v.works[cls][0]
            start = (lambda slot="a", how=None: {"all": self.one(cls, slot)}) if adds else lambda slot="a", how=how: {"do": "new" if how.get("make") else "call", "on": how["on"], "sel": how["sel"], "args": how["args"], "as": slot}
            if adds and self.names(cls): self.add(cls, "look", "", [start(), {"do": "look", "on": "a", "names": cls}])
            writable = [(m, setter(m)) for m in has if m["k"] == "p" and setter(m) and "class" not in m["is"] and not NO_CALL.match(m["n"])]
            sets = {}
            for p, s in writable:
                values = self.trials(p["t"], p["n"])
                if not values: continue
                sets[p["n"]] = (s, values)
                self.add(cls, "set", p["n"], [start(), *({"do": "call", "on": "a", "sel": s, "args": [x], "look": cls} for x in values)])
            full = [{"do": "call", "on": "a", "sel": s, "args": [v[0]]} for s, v in sets.values()]
            of = {q for c in self.i.above(cls) for p in self.i.classes[c]["of"] for q in self.i.adopted(p)}
            if "NSCopying" in of: self.add(cls, "copy", "copy", [start(), *full, {"do": "copy", "on": "a", "as": "b"}, {"do": "look", "on": "a", "names": cls}, {"do": "look", "on": "b", "names": cls}, {"do": "same", "on": "a", "with": "b"}])
            if "NSMutableCopying" in of: self.add(cls, "copy", "mutable", [start(), *full, {"do": "mutable", "on": "a", "as": "b"}, {"do": "look", "on": "b", "names": cls}, {"do": "same", "on": "a", "with": "b"}])
            if of & {"NSCoding", "NSSecureCoding"}: self.add(cls, "code", "", [start(), *full, {"do": "code", "on": "a", "as": "b"}, {"do": "look", "on": "a", "names": cls}, {"do": "look", "on": "b", "names": cls}, {"do": "same", "on": "a", "with": "b"}])
            steps = [start("a"), start("b"), {"do": "same", "on": "a", "with": "b"}]
            for s, v in sets.values():
                steps += [{"do": "call", "on": "b", "sel": s, "args": [v[0]]}, {"do": "same", "on": "a", "with": "b"}, {"do": "call", "on": "a", "sel": s, "args": [v[0]]}, {"do": "same", "on": "a", "with": "b"}]
            if not adds: self.add(cls, "equal", " ".join(sets), steps)
            for k, x in enumerate(how["args"]):  # which of what it was made with counts when two are compared
                m = next((m for _, m in self.v.makers(cls) if m["n"] == how["sel"]), None)
                try: other = self.v.value(*m["args"][k], 2 * k + 1) if m else x
                except Unknown: continue
                if other != x: self.add(cls, "equal with", str(k), [start("a"), start("b", {**how, "args": [*how["args"][:k], other, *how["args"][k + 1:]]}), {"do": "same", "on": "a", "with": "b"}])
            told = next(((s, v[0]) for n, (s, v) in sets.items() if n == "delegate"), None)
            for m in has:
                if m["k"] != "-" or NO_CALL.match(m["n"]) or m.get("open") or not m["args"] and self.i.code(m["t"]) != "v": continue
                for v in range(2 if m["args"] else 1):
                    try: args = self.v.args(m, v)
                    except Unknown: break
                    before = [{"do": "call", "on": "a", "sel": told[0], "args": [told[1]]}] if told and m["n"] != told[0] else []
                    waits = self.wait(args) or ([{"do": "wait", "for": 1, "most": 0.4}] if told or '"methods"' in json.dumps(args) else [])
                    self.add(cls, "method", "-" + m["n"], [start(), *before, {"do": "call", "on": "a", "sel": m["n"], "args": args, "look": cls, "as": "r"}, *waits], v)
                    for k, (t, n) in enumerate(m["args"]):
                        if v == 0 and self.i.code(t) == "@" and args[k] is not None: self.add(cls, "method nil", "-" + m["n"], [start(), {"do": "call", "on": "a", "sel": m["n"], "args": [*args[:k], None, *args[k + 1:]], "look": cls}], k)
        return self.sessions

    # ---- what no rule has seen: whole histories, as programs make them

    def fresh(self, seed, each=4, deep=5):
        """EACH histories for every class that can be made: made in some way, then up to DEEP setters and methods in any order, and a look at everything after each. They measure the rules (they weren't made from these), and show where
        what one thing does depends on what was done before"""
        from interface import setter
        from values import Unknown, Wild
        for cls in self.classes:
            adds, way = "adds" in self.i.classes[cls], self.v.works.get(cls)
            if self.i.classes[cls].get("own") or not adds and not way: continue
            w = Wild(self.i, self.v.works, f"{seed} {cls}")  # the same questions for a class whatever other classes there are
            has, good = self.members(cls), {h["sel"] for h in way or ()}
            makers = [(sign, m) for sign, m in self.v.makers(cls) if m["n"] in good and m["args"]] if not adds else []
            acts = [(setter(m), [(m["t"], m["n"])]) for m in has if m["k"] == "p" and setter(m) and "class" not in m["is"] and not NO_CALL.match(m["n"])]
            acts += [(m["n"], m["args"]) for m in has if m["k"] == "-" and not NO_CALL.match(m["n"]) and not m.get("open") and (m["args"] or self.i.code(m["t"]) == "v")]
            for n in range(each if acts or makers else 0):
                try:
                    if adds: begin = self.one(cls)
                    elif makers and w.r.random() < 0.7:
                        sign, m = w.r.choice(makers)
                        begin = [{"do": "new" if sign == "-" else "call", "on": cls, "sel": m["n"], "args": w.args(m), "as": "a"}]
                    else: h = way[0]; begin = [{"do": "new" if h.get("make") else "call", "on": h["on"], "sel": h["sel"], "args": h["args"], "as": "a"}]
                except Unknown: continue
                if not begin: break
                steps = [*begin, {"do": "look", "on": "a", "names": cls}]
                for s, args in w.r.sample(acts, min(len(acts), w.r.randrange(1, deep + 1))):
                    try: given = [w.value(t, x, 0, 1) for t, x in args]
                    except Unknown: continue
                    steps += [{"do": "call", "on": "a", "sel": s, "args": given, "look": cls}, *self.wait(given)]
                self.add(cls, "fresh", begin[0].get("sel", ""), steps, n)
        return self.sessions

    def trials(self, t, name):
        """What to set a property to, one after the other: two ordinary values, nothing, and the edges"""
        from values import Unknown
        code = self.i.code(t)
        try: out = [self.v.value(t, name, 0), self.v.value(t, name, 1)]
        except Unknown: return []
        if r := re.match(r"enum (\w+)$", self.i.real(t)):
            some = [int(x[1]) for x in (self.i.enums.get(r[1]) or {"has": []})["has"] if x[2] != ""]
            return list(dict.fromkeys([*out, *some[:12], 9999]))
        if code == "B": return [True, False]
        if code in ("d", "f"): return [*out, 0, -1.5, 1000000.5]
        if len(code) == 1 and code in "cCsSiIqQ": return [*out, 0, *([-2] if code in "csiq" else []), 100000]
        if code.startswith("{"): return out
        return [*out, None]


def works(sessions):
    """{class: [how it was made]} from the answers of the first round: those that gave one that lives, with the most given first"""
    out = collections.defaultdict(list)
    for s in sessions:
        if s["q"] != "make" or s.get("end") or not s.get("said"): continue
        first, step = s["said"][0], s["steps"][0]
        if isinstance(first, dict) and "c" in first and len(s["said"]) == len(s["steps"]):
            out[s["c"]].append({"on": step["on"], **({"make": 1} if step["do"] == "new" else {}), "sel": step["sel"], "args": step["args"]})
    rank = lambda h: (not re.match(r"init", h["sel"]) and not h["args"], -len(h["args"]), "null" in json.dumps(h["args"]))
    return {k: sorted(v, key=rank) for k, v in out.items()}


# ---- where the questions are put

def on_mac(files):
    """files: [(questions, answers)]. The machine that is up answers, each question twice"""
    H, L = HERE.parent.parent / "mac-host", Path(os.environ.get("LAB_MAC") or Path.home() / "Aurora/darling-lab")
    name, guest = os.environ.setdefault("NAME", "ask"), os.environ.get("GUEST_FOLDER") or "/tmp/objc-lab"  # another folder for a second one at the same time
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["xcrun", "clang", "-arch", "arm64", "-mmacosx-version-min=11.0", "-O1", "-w", "-fblocks", "-fno-objc-arc", "-framework", "Foundation", "-framework", "CoreFoundation", "-o", f"{t}/probe", str(HERE / "probe.m")], check=True)
        there = Path(t, "there")
        there.write_text(f"#!/bin/bash\nexec python3 {H}/macos/ask.py {L}/macos/{name}/line \"cd /; exec $(printf '%q ' \"$@\") 2>/dev/null\"\n".replace("$(printf", "\\$(printf") if False else
                         f"#!/bin/bash\nexec python3 {H}/macos/ask.py {L}/macos/{name}/line \"cd /; exec $(printf '%q ' \"$@\") 2>/dev/null\"\n")
        there.chmod(0o755)
        subprocess.run([str(H / "mac"), "sh", f"rm -rf {guest}; mkdir -p {guest}"], check=True)
        subprocess.run([str(H / "mac"), "put", "-C", t, "probe", guest], check=True, stdout=subprocess.DEVNULL)
        for q, a in files:
            subprocess.run([str(H / "mac"), "put", "-C", str(Path(q).parent), Path(q).name, guest], check=True, stdout=subprocess.DEVNULL)
            for again, parts in (("", "6"), (".again", "5")):
                r = subprocess.run([sys.executable, "-B", str(HERE / "drive.py"), f"{guest}/probe", str(q), str(a) + again, str(there)], env={**os.environ, "GUEST_FILE": f"{guest}/{Path(q).name}", "PARTS": parts}, stdout=subprocess.DEVNULL)
                if r.returncode: print(f"{Path(q).name}{again}: the questions ended with {r.returncode}", flush=True)


def on_darling(files):
    """darling_once, and once more for those that it said nothing about: beside many others a whole framework sometimes stays without a word"""
    files, had = list(files), set()
    for q, a in darling_once(files): had.add(q); yield q, a
    left = [(q, a) for q, a in files if q not in had]
    if left and had: yield from darling_once(left)


def darling_once(files):
    """In the lab: the same files, [(questions, answers)], in Darling's sandbox, all in one; gives each pair as soon as it is answered"""
    lab = Path(os.environ.get("LAB", "/srv/lab"))
    place, run = lab / f"probes/objc-{os.getpid()}", lab / f"runs/objc-{os.getpid()}"
    place.mkdir(parents=True)
    os.environ.setdefault("BUILD", str(lab / "builds/all95-lab"))
    side, left = os.environ.get("SIDE_BY_SIDE") or str(min(14, os.cpu_count() or 4)), {Path(q).stem: (q, a) for q, a in files}
    try:
        r = subprocess.run([str(lab / "suite/guest_build.sh"), os.environ.get("ARCH", "arm64"), str(place / "probe"), "11.0", str(HERE / "probe.m")], capture_output=True, text=True)
        if r.returncode: sys.exit("the questioner doesn't build:\n" + (r.stdout + r.stderr)[-1500:])
        for q, _ in files: (place / f"{Path(q).stem}.questions").write_bytes(Path(q).read_bytes())
        (place / "drive.py").write_bytes((HERE / "drive.py").read_bytes())
        env = {**os.environ, "LIMIT": os.environ.get("LIMIT", "7000"), "MACLAB_PARTS": os.environ.get("PARTS") or str(lab / "parts-dev")}
        with tempfile.TemporaryFile("w+") as told:
            job = subprocess.Popen([str(HERE.parent.parent / "cloud/as-lab.sh"), "env", f"MACLAB_RUN={run}", "MACLAB_PASS=PARTS KINDS LAST_WORDS", "LAST_WORDS=1", f"PARTS={side}", f"KINDS={os.environ.get('KINDS', '')}", str(lab / "suite/debug_keep.sh"), "objc.sh", f"/probes/{place.name}"], env=env, stdout=told, stderr=subprocess.STDOUT, cwd=lab)
            while left:
                over = job.poll() is not None
                for stem, (q, a) in list(left.items()):
                    got = run / f"{stem}.answers"
                    if not Path(str(got) + ".said").exists(): continue
                    Path(a).write_bytes(got.read_bytes()); Path(str(a) + ".said").write_bytes(Path(str(got) + ".said").read_bytes())
                    del left[stem]
                    yield q, a
                if over: break
                time.sleep(1)
            job.wait()
            if (run / "kinds.txt").exists(): (lab / "factory/objc/kinds.txt").write_bytes((run / "kinds.txt").read_bytes())
            if len(left) == len(files): told.seek(0); sys.exit("Darling said nothing:\n" + told.read()[-1500:])
    finally:
        subprocess.run(["chmod", "-R", "u+w", str(run)], stderr=subprocess.DEVNULL)
        subprocess.run(["rm", "-rf", str(run), str(run) + ".log", str(place)])


def join(sessions, answers, again=None):
    """The sessions with what was said; a step that was not answered alike twice is {"varies": 1}"""
    a = {x["id"]: x for x in map(json.loads, open(answers, encoding="utf-8"))}
    b = {x["id"]: x for x in map(json.loads, open(again, encoding="utf-8"))} if again else None
    out = []
    for s in sessions:
        x = a.get(s["id"])
        if not x: continue
        said = x["said"]
        if b is not None:
            y = b.get(s["id"], {"said": []})
            said = [p if k < len(y["said"]) and y["said"][k] == p else {"varies": 1} for k, p in enumerate(said)]
        out.append({**s, "said": said, **({"end": x["end"]} if x.get("end") else {})})
    return out


def write(path, head, sessions):
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(head, separators=(",", ":")) + "\n")
        for s in sessions: f.write(json.dumps({k: v for k, v in s.items() if k in ("id", "steps", "most")}, separators=(",", ":")) + "\n")


def read(path):
    with lzma.open(path, "rt", encoding="utf-8") as f:
        head, *rest = map(json.loads, f)
    return head, rest


def learned(framework):
    """(first line, [sessions with macOS's answers])"""
    head, rest = read(LEARNED / f"{framework}.jsonl.xz")
    return {**head, "public": lzma.decompress((HERE / "learned/public.txt.xz").read_bytes()).decode().split("\n")}, rest


def mac(frameworks):
    from interface import Interface
    i = Interface()
    LEARNED.mkdir(exist_ok=True)
    if frameworks == ["all"]: frameworks = [w for w in i.files if w not in ("Matter", "System")]  # two thousand classes for lamps and locks; and no classes at all
    known = []
    for f in sorted(LEARNED.glob("*.jsonl.xz")):  # how the classes of the other frameworks are made
        if (w := f.name.split(".")[0]) not in frameworks: known += [s for s in learned(w)[1] if s["q"] == "make"]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        def ask(some, n, makes):
            """One round for these frameworks: {framework: answered sessions}"""
            askers, files, out = {}, [], {}
            for w in some:
                a = askers[w] = Asker(i, w, makes)
                a.first() if n == 1 else a.second(first.get(w, []))
                if a.sessions:
                    write(t / f"{w}.{n}", a.head(), a.sessions)
                    files.append((t / f"{w}.{n}", t / f"{w}.{n}.said"))
            on_mac(files)
            for q, said in files:
                if Path(str(said) + ".again").exists(): out[q.stem] = join(askers[q.stem].sessions, said, str(said) + ".again")
                else: print(f"{q.stem}: NO ANSWER in round {n}", flush=True)
            return askers, out
        _, first = ask(frameworks, 1, None)
        print(f"round 1: {sum(map(len, first.values()))} sessions on {len(first)} frameworks", flush=True)
        makes = works(known + sum(first.values(), []))
        for w in frameworks:
            askers, second = ask([w], 2, makes)
            all_ = [{**s, "id": k} for k, s in enumerate(first.get(w, []) + second.get(w, []))]
            if not all_: continue
            head = askers[w].head()
            (LEARNED / "public.txt.xz").write_bytes(lzma.compress("\n".join(c for c in head.pop("public") if "+" not in c).encode(), preset=9 | lzma.PRESET_EXTREME))
            data = "\n".join([json.dumps(head, separators=(",", ":")), *(json.dumps(s, separators=(",", ":"), ensure_ascii=False) for s in all_)]) + "\n"
            (LEARNED / f"{w}.jsonl.xz").write_bytes(lzma.compress(data.encode(), preset=9 | lzma.PRESET_EXTREME))
            print(f"{w}: {len(askers[w].classes)} classes, {len(all_)} sessions, {sum(len(s['said']) for s in all_)} answers, {sum('end' in s for s in all_)} ended the program, {(LEARNED / f'{w}.jsonl.xz').stat().st_size // 1024} KB", flush=True)


def fresh(frameworks):
    """macOS's answers to histories that no rule was made from: learned/fresh/FRAMEWORK.jsonl.xz (SEED, EACH: how many for a class; TO: another folder in learned, such as found, that the rules do learn from)"""
    from interface import Interface
    i = Interface()
    if frameworks == ["all"]: frameworks = [w for w in i.files if w not in ("Matter", "System")]
    makes = works([s for f in sorted((HERE / "learned").glob("*.jsonl.xz")) for s in read(f)[1] if s["q"] == "make"])
    to = HERE / "learned" / (os.environ.get("TO") or "fresh"); to.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        askers, files = {}, []
        for w in frameworks:
            a = askers[w] = Asker(i, w, makes)
            if a.fresh(os.environ.get("SEED") or "one", int(os.environ.get("EACH") or 4)): write(Path(t, w), a.head(), a.sessions); files.append((Path(t, w), Path(t, w + ".said")))
        print(f"{sum(len(a.sessions) for a in askers.values())} histories on {len(files)} frameworks", flush=True)
        for q, said in files:
            on_mac([(q, said)])
            if not Path(str(said) + ".again").exists(): print(f"{q.name}: NO ANSWER", flush=True); continue
            head, some = askers[q.name].head(), join(askers[q.name].sessions, said, str(said) + ".again")
            head.pop("public")
            data = "\n".join([json.dumps(head, separators=(",", ":")), *(json.dumps(s, separators=(",", ":"), ensure_ascii=False) for s in some)]) + "\n"
            (to / f"{q.name}.jsonl.xz").write_bytes(lzma.compress(data.encode(), preset=9 | lzma.PRESET_EXTREME))
            print(f"{q.name}: {len(some)} histories, {sum(len(s['said']) for s in some)} answers, {sum('end' in s for s in some)} ended the program", flush=True)


def differences(a, b, fixed=frozenset(), cls="", at=""):
    """What macOS (a) and Darling (b) tell differently: [(class, what of it, macOS, Darling)]. An exception counts by its name, not its words; a yes is 1; and of an object whose class can't change (FIXED: copying gives itself)
    nobody can tell whether it is the one that was given or an equal one"""
    if isinstance(a, bool): a = int(a)
    if isinstance(b, bool): b = int(b)
    if a == b: return []
    if isinstance(b, dict) and set(b) == {"is"} and isinstance(a, (str, int, float)) or isinstance(a, dict) and set(a) == {"is"} and isinstance(b, (str, int, float)): return []  # a text or a number that was given
    if isinstance(a, dict) and isinstance(b, dict):
        if "x" in a and "x" in b: return [] if a["x"] == b["x"] else [(cls, at, a, b)]
        if set(b) == {"is"} and a.get("c") in fixed: return []
        if a.get("c") != b.get("c") or ("x" in a) != ("x" in b) or ("none" in a) != ("none" in b): return [(cls, at, a, b)]
        cls, out = a.get("c", cls), []
        for k in dict.fromkeys([*a, *b]):
            if k not in a or k not in b: out.append((cls, at if k in ("text", "has") and at else k, a.get(k, "nothing"), b.get(k, "nothing")))
            elif k == "has": out += [d for p in dict.fromkeys([*a[k], *b[k]]) for d in (differences(a[k][p], b[k][p], fixed, cls, p) if p in a[k] and p in b[k] else [(cls, p, a[k].get(p, "nothing"), b[k].get(p, "nothing"))])] if isinstance(a[k], dict) and isinstance(b[k], dict) else differences(a[k], b[k], fixed, cls, at)
            else: out += differences(a[k], b[k], fixed, cls, k if k not in ("said", "now", "c", "text", "dict", "result", "errors") else at)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [d for x, y in zip(a, b) for d in differences(x, y, fixed, cls, at)]
    return [(cls, at, a, b)]


def immutable():
    """The classes whose copy is the object itself, on macOS"""
    out = {"NSString", "NSNumber", "NSDate", "NSURL", "NSUUID", "NSTimeZone", "NSLocale", "NSData"}
    for f in (HERE / "learned").glob("*.jsonl.xz"):
        for s in read(f)[1]:
            if s["q"] == "copy" and any(isinstance(x, dict) and x.get("itself") and "equal" not in x for x in s["said"]): out.add(s["c"])
    return frozenset(out)


HEARD = f"here{os.environ.get('SAYS', '')}.jsonl"  # SAYS=-plain: Darling's answers go into here-plain.jsonl (repair.py: those without the factory)
SCORES = Path(os.environ.get("SCORES") or HERE / "scores.tsv")  # framework, answers that are macOS's, answers of macOS: a later run that is worse says so
STAND_INS = HERE / "stand-ins.tsv"


def told(causes, most):
    """The differences by what is wrong: how often, the class and what of it, macOS's and Darling's for one of them"""
    rows = sorted(causes.items(), key=lambda x: -len(x[1]))
    return "".join(f"{len(some):6} {c} {at}: macOS {some[0][0][:130]} | Darling {some[0][1][:130]}\n" for (c, at, _), some in rows[:most])


def here(frameworks):
    lab = Path(os.environ.get("LAB", "/srv/lab"))
    if frameworks == ["all"]: frameworks = sorted(f.name.split(".")[0] for f in LEARNED.glob("*.jsonl.xz"))
    asked, files = {}, []
    for w in frameworks:
        if not (LEARNED / f"{w}.jsonl.xz").exists(): print(f"{w}: macOS was never asked", flush=True); continue
        head, asked[w] = learned(w)
        place = lab / f"factory/objc/{w}"
        place.mkdir(parents=True, exist_ok=True)
        write(place / f"{w}.asked", head, asked[w])
        files.append((place / f"{w}.asked", place / HEARD))
        (place / HEARD).unlink(missing_ok=True)
    before = dict((r[0], (int(r[1]), int(r[2]), *r[3:])) for r in (l.split("\t") for l in SCORES.read_text().splitlines())) if SCORES.exists() else {}
    total, fixed, everywhere, missing = [0, 0], immutable(), collections.OrderedDict(), set(asked)
    for q, _ in on_darling(files):
        w = Path(q).stem
        sessions, place = asked[w], lab / f"factory/objc/{w}"
        missing.discard(w)
        got = heard(place / HEARD)
        differs, causes = collections.OrderedDict(), collections.OrderedDict()
        def each(s, k, said, ours, wrong):
            differs.setdefault((s["c"], s["q"], s["m"]), []).append((s["steps"][k], said, ours))
            for c, at, x, y in {(c or s["c"], at or s["m"], json.dumps(x, sort_keys=True), json.dumps(y, sort_keys=True)) for c, at, x, y in wrong}:
                for where in (causes, everywhere): where.setdefault((c, at, y[:40] if y in ("null", '"nothing"') or y.startswith(('{"x"', '{"none"', '{"is"')) else "another"), []).append((x, y))
        same, of = score(sessions, got, each, fixed)
        total[0] += same; total[1] += of
        short = lambda x: json.dumps(x, ensure_ascii=False)[:300]
        (place / "differs.txt").write_text("".join(f"{c} {q} {m}: {len(some)}\n" + "".join(f"    {short({k: v for k, v in s.items() if k != 'names'})}\n        macOS   {short(a)}\n        Darling {short(b)}\n" for s, a, b in some[:3]) for (c, q, m), some in differs.items()))
        old, which = before.get(w), hashlib.sha256((LEARNED / f"{w}.jsonl.xz").read_bytes()).hexdigest()[:8]  # another recording has other questions
        if old and old[2:] != (which,): old = None
        worse = f" WORSE than before: {old[0]} of {old[1]}" if old and same / max(of, 1) < old[0] / max(old[1], 1) - 0.0005 else f" (before: {100 * old[0] / max(old[1], 1):.1f} %)" if old else ""
        print(f"{w}: {same} of {of} answers are macOS's ({100 * same / max(of, 1):.1f} %){worse}; {sum(1 for x in got.values() if x.get('end'))} ended the program", flush=True)
        (place / "causes.txt").write_text(told(causes, 100000))
        if len(asked) == 1 and os.environ.get("SHOW"): print(told(causes, int(os.environ["SHOW"])), end="")
        before[w] = (same, of, which)
        SCORES.write_text("".join("\t".join(map(str, (w, *x))) + "\n" for w, x in sorted(before.items())))
    if missing: print("Darling said nothing on", *sorted(missing), flush=True)
    if len(asked) > 1: print(f"all: {total[0]} of {total[1]} ({100 * total[0] / max(total[1], 1):.1f} %)")
    if len(asked) > 1 and os.environ.get("SHOW"): print(told(everywhere, int(os.environ["SHOW"])), end="")


def heard(path): return {x["id"]: x for x in map(json.loads, open(path, encoding="utf-8"))} if path.exists() else {}


def moved(frameworks, before="-plain", after=""):
    """What another build of Darling changed in its answers, between here-BEFORE.jsonl and here-AFTER.jsonl: {(class, which of its values or methods): [right before and wrong now, wrong before and right now, an example of the first]}"""
    lab, fixed, out = Path(os.environ.get("LAB", "/srv/lab")), immutable(), {}
    for w in frameworks:
        place = lab / f"factory/objc/{w}"
        a, b = heard(place / f"here{before}.jsonl"), heard(place / f"here{after}.jsonl")
        if not a or not b: continue
        for s in learned(w)[1]:
            x, y = a.get(s["id"], {"said": []}), b.get(s["id"], {"said": []})
            for k, said in enumerate(s["said"]):
                if said == {"varies": 1}: continue
                p, q = (g["said"][k] if k < len(g["said"]) else None for g in (x, y))
                if p == q: continue
                was, now = ({(c or s["c"], at or s["m"]): (u, v) for c, at, u, v in (differences(said, g, fixed) if g is not None else [("", "", said, {"none": "answer"})])} for g in (p, q))
                whole = (s["c"], s["m"])
                for at in set(was) | set(now):
                    if at in was and at in now or at in now and whole in was and at != whole: continue  # wrong both times, or nothing had come before that could be right
                    row = out.setdefault(at, [0, 0, None]); row[at in was] += 1
                    if at in now and row[2] is None: row[2] = [w, s["id"], *now[at]]
    return out


def kinds(_):
    """In the lab: which private classes of Darling stand for a public one (what +[NSWorkspace sharedWorkspace] gives is an NSWorkspace_linux)? What those answer isn't lacking (have.py). To be asked once for each version of Darling, of
    the parts without what the factory wrote (plain.sh): PARTS=$LAB/parts-plain ask.py kinds"""
    lab, files, public = Path(os.environ.get("LAB", "/srv/lab")), [], set()
    os.environ["KINDS"] = "1"
    for f in sorted(LEARNED.glob("*.jsonl.xz")):
        w = f.name.split(".")[0]
        head, sessions = learned(w)
        place = lab / f"factory/objc/{w}"
        place.mkdir(parents=True, exist_ok=True)
        write(place / f"{w}.kinds", head, [s for s in sessions if s["q"] in ("make", "make nil", "make case", "class") and not s.get("end")])
        files.append((place / f"{w}.kinds", place / "kinds.jsonl")); public |= set(head["public"])
    print(sum(1 for _ in on_darling(files)), "frameworks")
    out = {}
    for line in (lab / "factory/objc/kinds.txt").read_text().splitlines():
        real, of = line.split(" ") if " " in line else (line, "")
        if of: out.setdefault(of, set()).add(real)
    some = {k: v for k, v in out.items() if v != {k}}
    STAND_INS.write_text("# which classes the objects really have that Darling hands out as one of a public class (ask.py kinds)\n" + "".join(f"{k}\t{' '.join(sorted(v))}\n" for k, v in sorted(some.items())))
    print(len(some), "public classes have private ones standing for them")


def score(sessions, got, each=None, fixed=frozenset()):
    """(answers that are the same, answers that macOS gave and that hold still)"""
    same = of = 0
    for s in sessions:
        g = got.get(s["id"], {"said": []})
        for k, said in enumerate(s["said"]):
            if said == {"varies": 1}: continue
            of += 1
            ours = g["said"][k] if k < len(g["said"]) else {"none": g.get("end", "answer")}
            wrong = differences(said, ours, fixed)
            same += not wrong
            if wrong and each: each(s, k, said, ours, wrong)
        if s.get("end"):
            of += 1; same += g.get("end") == s["end"]
    return same, of


def show(cls, word=""):
    from interface import Interface
    for f in LEARNED.glob("*.jsonl.xz"):
        head, sessions = learned(f.name.split(".")[0])
        for s in sessions:
            if s["c"] != cls or word not in s["q"] + " " + s["m"]: continue
            print(f"--- {s['q']} {s['m']} {s.get('v', '')}")
            for a, b in zip(s["steps"], [*s["said"], *[s.get("end", "?")] * 9]): print("   ", json.dumps({k: v for k, v in a.items() if k not in ("look", "names")})[:200], "=>", json.dumps(b)[:400])


if __name__ == "__main__":
    what, *names = sys.argv[1:]
    {"mac": mac, "fresh": fresh, "here": here, "kinds": kinds, "show": lambda x: show(*x)}[what](names)

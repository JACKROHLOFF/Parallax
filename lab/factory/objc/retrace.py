#!/usr/bin/env python3
"""retrace.py: turns recordings of real apps (seam/, farm/reference.py) into small programs that need no app: the life of each object that an app had from the system, from its making through every message
it got, with the same values. macOS and Darling are then asked the same thing (ask.py), in minutes instead of an app at a time, and every answer that differs is a fault that real apps meet.

  retrace.py harvest FILE|FOLDER...    recordings (APP.txt.xz, APP.seam.txt.xz) -> learned/real/N.asked.xz: lives that together hold every question that the apps asked, each with the apps that asked it
  retrace.py mac                       genuine macOS (mac-host/mac up ask) answers them: learned/real/N.jsonl.xz. From then on no Mac is needed
  RECORDING=learned/real ask.py here all    in the lab: Darling answers (SAYS and PARTS as always)
  retrace.py report [N]                in the lab, after that: what differs, by how many apps ask it
  retrace.py shrink OUT                in the lab: for each of these faults the shortest life that could still show it, as a new set of questions in learned/OUT (then: mac, here, report with RECORDING=learned/OUT)

A life is not exactly what happened in the app (loops are cut, blocks do nothing, the app's own subclasses become the system's class above them). That doesn't matter: macOS is asked again, so its answer is
true for exactly the program that Darling is asked with."""
import collections, hashlib, json, lzma, os, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
os.environ.setdefault("RECORDING", "learned/real")
sys.path[:0] = [str(HERE), str(HERE.parent.parent / "seam")]
import ask, seam
from interface import Interface

REAL = HERE / os.environ["RECORDING"]
MOST = int(os.environ.get("MOST", "30"))  # steps in one life
EACH = int(os.environ.get("EACH", "3"))   # how many variants of the same question (other values, another history) are kept
# beside what ask.py never calls: what waits for a person or another program, leaves the program, or reaches outside it
NEVER = re.compile(r"run(Modal|Operation|UntilDate|Mode|loop)?\b.*|.*[mM]odal.*|beginSheet.*|begin(With)?CompletionHandler:|open(URL|File|Application|Untitled|Document).*|launch.*|terminate.*|activate.*|hide.*|.*RequestAccess.*|request(?!With).*|.*[aA]uthoriz.*|nextEvent.*|sendEvent:|waitUntil.*|"
                   r"print:|.*trackMouse.*|popUp.*|show.*Panel.*|orderFront.*Panel:|(trash|link)Item.*|recycle.*|resume|setActivationPolicy:|registerForRemote.*|register(Event|Global).*|addGlobalMonitor.*|performClick:|performClose:|miniaturize:|"
                   r"countByEnumerating.*|start.*Monitor.*|invoke.*|lock.*|unlock.*|wait.*|signal|scheduled.*|fire|main|start|cancel.*|setDefaultCredential.*|.*ubiquit.*|writeTo.*|synchronize|removePersistentDomain.*|toggleFullScreen:|connect.*|isAccessibilityTrusted.*|sharedApplication|finishLaunching|stop:|postEvent.*|setMainMenu:")
# and what ask.py leaves out because it can't invent good questions about it; here a real app asked them
YET = re.compile(r"valueForKey(Path)?:|setValue:forKey(Path)?:|isEqual:|copy|mutableCopy|new|(instancesR|r)espondToSelector:|respondsToSelector:|initialize|classForCoder|bind:.*|unbind:|infoForBinding:|performSelector:(withObject:)?|dictionaryWithValuesForKeys:|className")
VALUES = re.compile(r'\s*(?:"((?:[^"\\]|\\.)*)"(?:\+\d+)?|(\w+?)(\d+)\(|<([\w.$]+)>|(@\w[\w:]*|@-?[\d.e+-]+)|(-?[\d.]+(?:e[+-]?\d+)?|-?inf|nan)|(\w+))')


class No(Exception):
    """This can't be said in a question"""


def text(s):
    return re.sub(r"\\(u[0-9a-f]{4}|.)", lambda m: chr(int(m[1][1:], 16)) if m[1][0] == "u" and len(m[1]) == 5 else m[1], s)


class Reader:
    """One value of a recording (put_value in seam.m), as an argument for probe.m"""

    def __init__(self, s, life):
        self.s, self.at, self.life = s, 0, life

    def which(self):
        m = re.compile("\2([0-9a-f]+)").match(self.s, self.at)
        if m: self.at = m.end(); return m[1]

    def eat(self, w):
        while self.s[self.at:self.at + 1] == " ": self.at += 1
        if self.s.startswith(w, self.at): self.at += len(w); return True

    def many(self, close=")"):
        out = []
        while not self.eat(close):
            if self.eat("..."): continue
            if self.at >= len(self.s): raise No("cut off")
            out.append(self.value()); self.eat(",")
            if close == ")" and self.eat(":"): out[-1] = [out[-1], self.value()]; self.eat(",")
        return out

    def value(self):
        s = self.s
        if self.eat("nil"): return None
        if self.eat("{"): return self.many("}")
        if self.eat('c"'): n = s.index('"', self.at); w = s[self.at:n]; self.at = n + 1; return w
        for word, make in (("url ", lambda v: {"url": v}), ("styled ", lambda v: {"text": v})):
            if self.eat(word): v = make(self.value()); self.which(); return v
        if self.eat("error "): d = self.value(); self.eat(" "); n = self.value(); self.which(); return {"error": [d, n]}
        if self.eat("class "): m = re.compile(r"[\w.$]+").match(s, self.at); self.at = m.end(); return {"class": self.life.public(m[0])}
        if self.eat("value "):
            v = self.value(); self.which()
            if isinstance(v, list) and len(v) == 2:
                flat = isinstance(v[0], list)
                return {"on": "NSValue", "sel": "valueWithRect:" if flat else "valueWithSize:", "args": [v]}
            raise No("a value")
        if self.eat("date"): self.which(); return {"date": 700000000}
        if self.eat("null"): self.which(); return {"null": 1}
        if self.eat("block"): return {"block": "v"}
        if self.eat("out"): return None
        if self.eat("<"):
            m = re.compile(r"([\w.$]+)(?:\x02([0-9a-f]+))?>").match(s, self.at)
            if not m: raise No("?")
            self.at = m.end(); return self.life.given(m[1], m[2])
        m = VALUES.match(s, self.at)
        if not m: raise No(s[self.at:self.at + 12])
        self.at = m.end()
        if m[1] is not None: self.which(); return text(m[1])
        if m[2]:
            if m[2] == "data": n = s.index(")", self.at); b = bytes.fromhex(s[self.at:n]); self.at = n + 1; self.which(); return {"data": b.decode("latin-1") if b.isascii() else "data"}
            if m[2] == "indexes": v = self.many(); self.which(); return {"on": "NSIndexSet", "sel": "indexSetWithIndexesInRange:", "args": [[v[0] if v else 0, len(v)]]}
            v = self.many(); self.which()
            return v if m[2] == "array" else {"set": v} if m[2] == "set" else {"dict": v}
        if m[5]:
            w = m[5][1:]
            return True if w == "true" else False if w == "false" else None if w == "nil" else float(w) if re.fullmatch(r"-?\d*\.\d+(e.*)?|-?\d+e.*", w) else int(w) if re.fullmatch(r"-?\d+", w) else w
        if m[6]:
            if m[6] in ("inf", "-inf", "nan"): raise No(m[6])
            return float(m[6]) if re.search(r"[.e]", m[6]) else int(m[6])
        raise No(m[7])


class Life:
    """What is known of one object at one moment: how it was made and what it was told"""
    __slots__ = ("cls", "made", "told", "slot")

    def __init__(self, cls, made): self.cls, self.made, self.told = cls, made, []


class App:
    """The objects of one recording, and the questions that their lives are"""

    def __init__(self, path, interface, name):
        self.r, self.i, self.name, self.lives, self.count = seam.Record(path, which=True), interface, name, {}, 0

    def public(self, name):
        for k in self.r.kinds.get(name, [name]):
            if k in self.i.classes and "+" not in k: return k
        raise No(f"no public class above {name}")

    def follow(self):
        """Through the recording, and at every call of the app what is known at that moment: (life of the object or None for a class, how much it was told before, the call)"""
        for c in self.r.calls:
            if c.kind == "c":  # objects that the system hands over
                continue
            if c.kind != "m" or c.who == "nil" or c.back is None: continue
            who, _, which = c.who.replace("super ", "").partition("\2")
            back, make = c.back[0] if c.back else "", None
            answer = re.search("^(?:a new |<|.*[)\"])([\\w.$]*)\2([0-9a-f]+)>?$", back)
            if c.who.startswith("+"):
                call = (None, who[1:], c)
            else:
                if c.name.startswith("init"):
                    self.lives[which] = life = Life(who, ("init", c)); self.count += 1; yield life, -1, c
                    if answer: self.lives[answer[2]] = life
                    continue
                life = self.lives.get(which)
                if not life or life.cls != who and not {life.cls, who} & set(self.r.chain(who)) & set(self.r.chain(life.cls)) and life.made: life = self.lives[which] = Life(who, None)
                self.count += 1; yield life, len(life.told), c; life.told.append(c); call = (life, len(life.told) - 1, c)
            if c.who.startswith("+"): self.count += 1; yield None, 0, c
            if answer and not back.startswith("a new ") and answer[1] and not c.name.startswith(("init", "alloc")):
                old = self.lives.get(answer[2])
                if not old or old.cls != answer[1]: self.lives[answer[2]] = Life(answer[1], ("call", *call))
            elif back.startswith("a new ") and answer: self.lives.pop(answer[2], None)

    def allowed(self, cls, c):
        if cls.lstrip("+") in ("NSTask", "NSPipe", "NSFileHandle", "NSRunLoop", "NSStream", "NSInputStream", "NSOutputStream"): return False  # looking at them waits for the other end
        return (not ask.NO_CALL.fullmatch(c.name) or YET.fullmatch(c.name)) and not NEVER.fullmatch(c.name) and not c.name.startswith("_") and "." not in c.name

    # ---- one life as a session

    def session(self, life, upto, call):
        """The steps up to and with this call"""
        s = Session(self)
        if life is None: s.call(self.public(call.who[1:]), call, "z"); return s
        if upto >= 0 and call.values and call.values[0].startswith("self "):  # a value: the recording says which
            s.add({"do": "value", "spec": Reader(call.values[0][5:], s).value(), "as": "o0"}, None); s.call("o0", call, "z"); return s
        slot = s.object(life, upto, 0)
        if upto >= 0: s.call(slot, call, "z")
        return s


class Session:
    def __init__(self, app): self.app, self.steps, self.slots, self.calls = app, [], {}, []

    def public(self, name): return self.app.public(name)

    def args(self, c):
        """The arguments of a call; those of a value begin with the value itself"""
        given = [v for v in c.values if not v.startswith("self ")]
        if given == ["no such method"]: raise No("no such method")
        out = []
        for v in given: r = Reader(v, self); out.append(r.value())
        if len(out) != c.name.count(":"): raise No("another number of arguments")
        return out

    def add(self, step, c):
        if len(self.steps) >= MOST: raise No("too long")
        self.steps.append(step); self.calls.append(c)

    def object(self, life, upto, deep):
        """The slot in which this object lies, after what it was told"""
        if id(life) in self.slots: return self.slots[id(life)]
        if deep > 4: raise No("too deep")
        slot = f"o{len(self.slots)}"; cls = self.public(life.cls); made = life.made
        if made is None: self.slots[id(life)] = slot; self.add({"do": "new", "on": cls, "sel": "init", "args": [], "as": slot}, None)
        elif made[0] == "init":
            c = made[1]
            if ask.NO_CALL.fullmatch(c.name) and not c.name.startswith("init"): raise No(c.name)
            a = self.args(c); self.slots[id(life)] = slot; self.add({"do": "new", "on": cls, "sel": c.name, "args": a, "as": slot}, c)
        else:
            _, owner, n, c = made
            on = self.public(n) if owner is None else self.object(owner, n, deep + 1)
            if not self.app.allowed(cls, c): raise No(c.name)
            a = self.args(c); self.slots[id(life)] = slot; self.add({"do": "call", "on": on, "sel": c.name, "args": a, "as": slot}, c)
        for c in life.told[:max(upto, 0)][-12:]:
            if not self.app.allowed(cls, c) or not re.match(r"(set|add|insert|remove|append|replace|move|select|register|update|layout|make|display|order|scroll|size|enable|disable|begin|end|delete|reload|expand|collapse|push|pop|bind|toggle|increment|clear|reset|invalidate|fill|stroke|line|curve|close)", c.name): continue
            try: self.call(slot, c)
            except No: pass
        return slot

    def given(self, cls, which):
        """An object as an argument: from its own life if that is known"""
        life = self.app.lives.get(which)
        if life and (life.cls == cls or {life.cls, cls} & set(self.app.r.chain(cls)) & set(self.app.r.chain(life.cls))): return {"slot": self.object(life, len(life.told), 1)}
        name = self.public(cls)
        if name == "NSObject" or cls not in self.app.r.kinds: return {"on": "NSObject", "make": 1, "sel": "init", "args": []}
        return {"on": name, "make": 1, "sel": "init", "args": []}

    def call(self, slot, c, keep=None):
        before = len(self.steps)
        try: a = self.args(c)
        except No:
            del self.steps[before:], self.calls[before:]; raise
        self.add({"do": "call", "on": slot, "sel": c.name, "args": a, **({"as": keep} if keep else {})}, c)


def shape(v):
    """What kind of value it is, so that two questions that differ only in a text or a number count as one kind"""
    if isinstance(v, bool): return str(v)
    if isinstance(v, (int, float)): return "0" if v == 0 else "1" if v == 1 else "-" if v < 0 else "n"
    if isinstance(v, str): return "s" if v else "e"
    if v is None: return "nil"
    if isinstance(v, list): return "[" + ",".join(shape(x) for x in v[:4]) + "]"
    return "{" + ",".join(f"{k}{'' if k in ('slot', 'date') else ':' + shape(x) if k not in ('sel', 'on', 'class') else ':' + str(x)}" for k, x in v.items()) + "}"


def harvest(paths):
    i = Interface(); REAL.mkdir(exist_ok=True, parents=True)
    files = [f for p in map(Path, paths) for f in (sorted(p.glob("*.txt.xz")) if p.is_dir() else [p])]
    kept, asked, no, seen = {}, collections.defaultdict(set), collections.Counter(), collections.Counter()
    for f in files:
        name = f.name.split(".")[0]; app = App(f, i, name)
        if not any("\2" in c.who for c in app.r.calls[:4000]): print(f"{name}: recorded before objects were told apart", flush=True); continue
        new = good = 0
        for life, upto, c in app.follow():
            who = c.who.replace("super ", "").partition("\2")[0]
            try:
                cls = ("+" if who.startswith("+") else "") + app.public(who.lstrip("+"))
                key = f"{cls} {c.name}"
                if (upto >= 0 or cls in ("NSTask", "NSPipe", "NSFileHandle")) and not app.allowed(cls, c): no["never called"] += 1; continue
                by = [v for v in c.values if not v.startswith("self ")]
                rough = (key, re.sub(r"\d+", "n", "|".join(re.sub("\2[0-9a-f]+|\"(?:[^\"\\\\]|\\\\.)+\"", "s", v) for v in by)))  # cheap: seen often enough already?
                asked[key].add(name); seen[rough] += 1
                if seen[rough] > 4 * EACH: continue
                s = app.session(life, upto, c)
            except No as e: no[str(e) if len(str(e)) < 30 and " " in str(e) else "a value"] += 1; continue
            except (ValueError, IndexError, RecursionError) as e: no[type(e).__name__] += 1; continue
            good += 1
            last = s.steps[-1]; sign = (key, "".join(shape(a) for a in last["args"]), len(s.steps) > 2)
            if sum(k[0] == key and k[2] == sign[2] for k in list(kept)[-400:]) >= 4 * EACH and sign not in kept: continue
            some = kept.setdefault(sign, [])
            said = json.dumps(s.steps, sort_keys=True)
            if len(some) < (EACH if len(s.steps) > 2 else 2) and all(x[1] != said for x in some): some.append((s, said, cls, c.name)); new += 1
        print(f"{name}: {app.count} questions, {good} can be asked again, {new} new", flush=True)
    write(i, [(s.steps, cls, sel, sorted(asked[f"{cls} {sel}"]), [t["as"] for t, c in zip(s.steps, s.calls) if c is None and t["do"] == "new"]) for some in kept.values() for s, _, cls, sel in some])
    with lzma.open(REAL / "asked.tsv.xz", "wt") as f: f.write("".join(f"{k}\t{' '.join(sorted(v))}\n" for k, v in sorted(asked.items(), key=lambda x: -len(x[1]))))
    print(f"{len(asked)} different messages, {sum(len(x) for x in kept.values())} small programs; left out: {no.most_common(12)}")


def write(i, lives):
    """The questions, by the framework that their last message belongs to"""
    by = collections.defaultdict(list)
    for x in lives: by[i.classes[x[1].lstrip("+")]["by"]].append(x)
    for w, some in by.items():
        a = ask.Asker(i, w); sessions = []
        for steps, cls, sel, apps, invented in some:
            on = steps[-1]["on"]; owner = steps[-1]["as"] if steps[-1]["do"] == "new" else on if on.startswith("o") and on[1:].isdigit() else None
            look = [{"do": "look", "on": owner, "names": a.names(cls)}] if owner and cls in i.classes else []
            sessions.append({"id": len(sessions), "c": cls.lstrip("+"), "q": "real", "m": ("+" if cls.startswith("+") else "-") + sel, "apps": apps, **({"invented": invented} if invented else {}), "steps": steps + look})
        a.classes = sorted({s["c"] for s in sessions if s["c"] in i.classes and "own" not in i.classes[s["c"]]}); head = a.head(); head.pop("public")
        data = "\n".join(json.dumps(x, separators=(",", ":")) for x in [head, *sessions]) + "\n"
        (REAL / f"{w}.asked.xz").write_bytes(lzma.compress(data.encode()))
        print(f"{w}: {len(sessions)} programs, {sum(len(s['steps']) for s in sessions)} steps")


def mac():
    public = lzma.decompress((HERE / "learned/public.txt.xz").read_bytes()).decode().split("\n")
    with tempfile.TemporaryDirectory() as t:
        files = []
        for f in sorted(REAL.glob("*.asked.xz")):
            head, sessions = ask.read(f); w = f.name.split(".")[0]
            ask.write(Path(t, w), {**head, "public": public}, sessions); files.append((Path(t, w), Path(t, w + ".said"), head, sessions))
        for q, said, head, sessions in files:
            ask.on_mac([(q, said)])
            if not Path(str(said) + ".again").exists(): print(f"{q.name}: NO ANSWER", flush=True); continue
            some = ask.join(sessions, said, str(said) + ".again")
            data = "\n".join([json.dumps(head, separators=(",", ":")), *(json.dumps(s, separators=(",", ":"), ensure_ascii=False) for s in some)]) + "\n"
            (REAL / f"{q.name}.jsonl.xz").write_bytes(lzma.compress(data.encode(), preset=9 | lzma.PRESET_EXTREME))
            print(f"{q.name}: {len(some)} programs, {sum(len(s['said']) for s in some)} answers, {sum('end' in s for s in some)} ended the program", flush=True)


PLACES = {"NSScreen", "NSProcessInfo", "NSFileManager"}  # these tell of the machine
PLACE = re.compile(r"/tmp/objc-lab|/probes/objc-\d+|/Volumes/SystemRoot|/private(?=/tmp|/var)|/var/folders/\w+/\w+/[TC0]|/Users/\w+|file://(?=/)|0x[0-9a-f]{6,}|\d\d?:\d\d(:\d\d)?\s?[AP]M|\d+/\d+/\d+")


def even(x):
    """An answer without what belongs to the place where it was given"""
    if isinstance(x, str): return PLACE.sub("", x).replace("//", "/")
    if isinstance(x, list): return [even(y) for y in x]
    if isinstance(x, dict): return {k: even(v) for k, v in x.items()}
    return x


def faults():
    """What Darling answers otherwise: {(class, method): {"apps", "direct", "some": [(session, step, macOS, Darling)]}}. Direct: the app was given another answer; the others are found by looking at the object afterwards,
    and count only when an app asks that too. Of each program only the first step that differs is counted: what follows may be its consequence"""
    lab = Path(os.environ.get("LAB", "/srv/lab")); out, i, fixed = {}, Interface(), ask.immutable()
    with lzma.open(REAL / "asked.tsv.xz", "rt") as f: users = {k: v.split() for k, v in (l.rstrip("\n").split("\t") for l in f)}
    def who(cls, name):  # the apps that ask this of a class or of one above or below it: a getter belongs to all of them
        return {a for c in (i.above(cls) if cls in i.classes else [cls]) for a in users.get(f"{c} {name}", ())}
    def add(c, at, both, s, k, apps, direct):
        e = out.setdefault((c, at), {"apps": set(), "direct": 0, "some": []}); e["apps"] |= apps; e["direct"] += direct; e["some"].append((s, k, *both))
    total = [0, 0]
    for f in sorted(REAL.glob("*.jsonl.xz")):
        w = f.name.split(".")[0]; got = ask.heard(lab / f"factory/objc/{w}/{ask.HEARD}")
        for s in ask.read(f)[1]:
            ours = got.get(s["id"], {"said": []})["said"]
            for k, a in enumerate(s["said"]):
                step = s["steps"][k]
                if a == {"varies": 1} or step.get("as") in s.get("invented", ()) or step.get("on") in s.get("invented", ()): continue  # nobody knows how the app got this object
                if step.get("on") in PLACES or s["c"] in PLACES: continue
                b = ours[k] if k < len(ours) else {"none": "answer"}; a, b = even(a), even(b); total[1] += step["do"] != "look"
                wrong = ask.differences(a, b, fixed, s["c"], "")
                if not wrong: total[0] += step["do"] != "look"; continue
                direct = None
                if step["do"] != "look":
                    cls = step["on"] if step["do"] == "new" or not step["on"][1:].isdigit() else owner(s, step["on"])
                    direct = next(((x, y) for c, at, x, y in wrong if not at), None)
                    if direct: add(cls, step["sel"], direct, s, k, set(s["apps"]) if step is s["steps"][-1] or k == len(s["steps"]) - 2 else who(cls, step["sel"]), True)
                for c, at, x, y in wrong:  # what the object says of itself: only what an app asks
                    if at and who(c or s["c"], at): add(c or s["c"], at, (x, y), s, k, who(c or s["c"], at), False)
                if step["do"] == "call" and not direct: total[0] += 1
                if direct: break
    return out, total


def owner(s, slot):
    """The class of what lies in a slot"""
    for t, a in zip(s["steps"], s["said"]):
        if t.get("as") == slot: return a["c"] if isinstance(a, dict) and "c" in a else t["on"] if t["do"] == "new" else s["c"]
    return s["c"]


def short(s, k):
    """The program in one line"""
    say = lambda t: (f"{t['as']} = " if t.get("as") else "") + (f"[{t['on']} {t['sel']}{' ' + json.dumps(t['args'], ensure_ascii=False)[:90] if t['args'] else ''}]" if "sel" in t else t["do"])
    steps = [say(t) for t in s["steps"][:k + 1]]; return "; ".join(steps if len(steps) < 5 else [steps[0], "...", *steps[-3:]])


def report(most=60):
    out, total = faults(); short_ = lambda x: json.dumps(x, ensure_ascii=False)[:150]
    print(f"{total[0]} of {total[1]} messages of real apps are answered as on macOS ({100 * total[0] / max(1, total[1]):.1f} %); {len(out)} different faults that an app asks for")
    for (c, at), e in sorted(out.items(), key=lambda x: (-len(x[1]["apps"]), -x[1]["direct"]))[:most]:
        s, k, x, y = min(e["some"], key=lambda z: z[1])
        print(f"{len(e['apps']):3} apps  {c} {at}{'' if e['direct'] else '  (state)'}: macOS {short_(x)} | Darling {short_(y)}\n          {short(s, k)[:300]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["harvest"] and a[1:]: harvest(a[1:])
    elif a == ["mac"]: mac()
    elif a[:1] == ["report"]: report(int((a[1:] or [60])[0]))
    else: print(__doc__)

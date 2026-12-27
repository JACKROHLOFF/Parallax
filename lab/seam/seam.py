#!/usr/bin/env python3
"""seam.py: compares what crossed the border between an app and the system on genuine macOS with what crossed it in Darling (recorded by seam.m), and says where the two part ways.

seam.py first MACOS DARLING [N]        one app: the first N (12) answers of the system that differ although it was asked the same, in the order in which the app got them. The first is where the trouble begins.
seam.py rank MACOS_FOLDER DARLING_FOLDER [N]   all apps that have a recording in both folders (APP.txt or APP.txt.xz; APP.2.txt a second one, for what changes by itself): which answers differ, in how many apps
seam.py lessons MACOS [MACOS_AGAIN] > FILE    macOS's answers for SEAM_TEACH (teach.h): Darling's app gets them where Darling's own differ; what macOS itself says differently the second time is left alone
seam.py questions MACOS > FILE         the same for a Darling on the other kind of processor: by what was asked instead of where. Only what macOS always answered alike
seam.py faults MACOS DARLING [N]       after a run with SEAM_TEACH: every answer that was wrong, with the app on macOS's way, each fault once (N: so many are shown, 40)
seam.py worth MACOS_FOLDER DARLING_FOLDER [N]  the same over many apps: which faults there are, in how many apps, and what is new with each app
seam.py wrong RESULTS [N]              the same for a run of farm.py with TEACH=1 (RESULTS: LAB/farm/results/TAG); each app's recording from macOS is found by itself
seam.py facts [APPS]                   writes facts.tsv.xz: what macOS answered alike whenever it was asked, in at least so many apps (3) of all recordings: true of macOS, and not of one app
seam.py known RESULTS [N]              any run of farm.py with SEAM=20, also of apps that nobody has recorded on macOS: which of these facts Darling answers otherwise, by the number of apps it did so in
seam.py show FILE PLACE|SELECTOR       every line about a place or a method
seam.py pack FILE...                   FILE.xz with nothing in it that belongs to this computer

An answer counts as the same if it means the same: another private class behind the same public one, a number that differs in its last digits, a path in another home folder. What differs between two
recordings on macOS (MACOS.2) says nothing about Darling, and is left out."""
import collections, concurrent.futures, lzma, math, os, re, sys
from pathlib import Path

NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w.])")
NOISE = [(re.compile(r"/Volumes/SystemRoot"), ""), (re.compile(r"/private(?=/(?:var|tmp|etc))"), ""), (re.compile(r"/Users/[^/\"\\ ]+"), "~"), (re.compile(r"/var/folders/[^\"\\ ]*?/[TCX](?=[/\"])"), "/tmp"),
         (re.compile(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", re.I), "UUID"), (re.compile(r"\b\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:\.\d+)?(?: ?[+-]\d{4}|Z)?"), "DATE"), (re.compile(r"0x[0-9a-f]{6,}"), "ADDRESS")]

WHICH = re.compile("\2[0-9a-f]+")  # put_which() in seam.m


def text_of(path):
    path = Path(path)
    if not path.exists() and Path(f"{path}.xz").exists():
        path = Path(f"{path}.xz")
    data = lzma.open(path).read() if path.suffix == ".xz" else path.read_bytes()
    return data.decode("utf-8", "replace")


class Call:
    __slots__ = ("kind", "thread", "place", "who", "name", "values", "back", "at", "part", "nth")

    def __init__(self, kind, thread, place, who, name, values, at):
        self.kind, self.thread, self.place, self.who, self.name, self.values, self.back, self.at = kind, thread, place, who, name, values, None, at

    def __str__(self):
        who = f"[{self.who} {self.name}]" if self.kind in "mc" else f"{self.name}()"
        return who + (" with " + ", ".join(self.values) if self.values else "")


class Record:
    """One recording: calls in their order, each findable by its place in the app."""

    def __init__(self, path, which=False):
        text = text_of(path)
        if not which:  # which object it was tells two runs apart, and nothing else
            text = WHICH.sub("", text)
        self.kinds, self.images, self.calls, open_calls, self.parts, part, self.processor = {}, {}, [], {}, [], "", ""  # "": the start, and what lies between two functions
        for line in text.split("\n"):
            p = line.split("\t")
            if p[0] == "I" and len(p) > 2:
                self.images[p[1]] = p[2] or "main"
            elif p[0] == "R":  # started again
                self.images, open_calls, part, self.processor = {}, {}, "", (p[1] if len(p) > 1 else "arm")
            elif p[0] == "P":
                part = p[2] if len(p) > 2 else ""
                if part and part not in self.parts:
                    self.parts.append(part)
            elif p[0] == "K" and len(p) > 1:
                self.kinds[p[1]] = p[1:]
            elif p[0] in ("m", "c") and len(p) > 5:
                c = Call(p[0], p[2], self.place(p[3]) if p[0] == "m" else f"{p[4]} {p[5]}", p[4], p[5], p[6:], len(self.calls))
                c.part = part
                self.calls.append(c)
                open_calls[p[1]] = c
            elif p[0] in ("f", "w") and len(p) > 4:
                c = Call(p[0], p[2], self.place(p[3]), "", p[4], p[5:], len(self.calls))
                c.part = part
                self.calls.append(c)
                open_calls[p[1]] = c
            elif p[0] == "=" and len(p) > 2 and p[1] in open_calls:
                open_calls.pop(p[1]).back = p[2:]
        self.by_place = collections.defaultdict(list)
        for c in self.calls:
            self.by_place[c.kind, c.place].append(c)

    def during(self, part):
        """What crossed the border while the app did one of its functions, as a record of its own"""
        r = Record.__new__(Record)
        r.processor, r.kinds, r.images, r.calls, r.parts, r.by_place = self.processor, self.kinds, self.images, [c for c in self.calls if c.part == part], [], collections.defaultdict(list)
        for c in r.calls:
            r.by_place[c.kind, c.place].append(c)
        return r

    def by_question(self):
        """The calls findable by what is asked, with what: for a recording of the app's other half (Intel, ARM), in which every place lies elsewhere"""
        if not hasattr(self, "asked"):
            self.asked = collections.defaultdict(list)
            for c in self.calls:
                sign = "+" if c.who.startswith("+") else ""
                self.asked[c.kind, c.place if c.kind == "c" else f"{sign}{self.public(c.who.replace('super ', '').lstrip('+'))} {c.name} {' '.join(c.values)}"].append(c)
        return self.asked

    def place(self, text):
        image, _, offset = text.partition("+")
        return f"{self.images.get(image, image)}+{offset}"

    def public(self, name):
        """The nearest class that has a public name, as far as names tell."""
        for k in self.kinds.get(name, [name]):
            if not re.match(r"_|NSConcrete|NSConstant|NSTagged|OS_|NSCF|NSKVONotifying_|\w+\.|_Tt|Swift", k):
                return k
        return name

    def chain(self, name):
        return self.kinds.get(name, [name])


def plain(text):
    for pattern, word in NOISE:
        text = pattern.sub(word, text)
    return text


def same(a, b, x, y):
    """Do the values a (of record x) and b (of y) mean the same?"""
    if a == b:
        return True
    if a is None or b is None:
        return False
    a, b = plain(a), plain(b)
    if a == b:
        return True
    names = re.compile(r"<([\w.$]+)>")
    if names.search(a) and names.search(b):
        na, nb = names.findall(a), names.findall(b)
        if len(na) == len(nb) and all(p == q or x.public(p) in y.chain(q) or y.public(q) in x.chain(p) for p, q in zip(na, nb)):
            a, b = names.sub("<>", a), names.sub("<>", b)
            if a == b:
                return True
    na, nb = NUMBER.findall(a), NUMBER.findall(b)
    if na and len(na) == len(nb) and NUMBER.sub("#", a) == NUMBER.sub("#", b):
        return all(math.isclose(float(p), float(q), rel_tol=2e-5, abs_tol=1e-5) for p, q in zip(na, nb))
    return False


def alike(p, q, x, y):
    return len(p) == len(q) and all(same(a, b, x, y) for a, b in zip(p, q))


def compare(mac, dar, noise=None):
    """[(verdict, call on macOS, call in Darling)] in macOS's order. Verdicts: answer (asked the same, answered otherwise), lost (it never came back), asked (the app asked otherwise: something went wrong before),
    never (the app didn't get there), raised (only macOS's didn't come back: there it is an exception)"""
    out, crossed = [], mac.processor and dar.processor and mac.processor != dar.processor  # the two halves of one app: what was asked says which call is which
    here, there = (mac.by_question(), dar.by_question()) if crossed else (mac.by_place, dar.by_place)
    again = (noise.by_question() if crossed else noise.by_place) if noise else None
    for (kind, place), calls in here.items():
        others, twice = there.get((kind, place), []), again.get((kind, place), []) if noise else None
        for i, c in enumerate(calls):
            o = others[i] if i < len(others) else None
            if twice is not None:  # does macOS itself say the same the second time?
                t = twice[i] if i < len(twice) else None
                if not t or t.name != c.name or not alike(c.values, t.values, mac, noise) or (c.back is None) != (t.back is None) or c.back and not alike(c.back, t.back, mac, noise):
                    continue
            if not o:
                if not others:
                    out.append(("never", c, None))
                break
            if o.name != c.name or not (same(c.who.replace("super ", ""), o.who.replace("super ", ""), mac, dar) or mac.public(c.who) in dar.chain(o.who) or dar.public(o.who) in mac.chain(c.who)) or not alike(c.values, o.values, mac, dar):
                out.append(("asked", c, o))
            elif c.back is None or o.back is None:
                if (c.back is None) != (o.back is None):
                    out.append(("lost" if o.back is None else "raised", c, o))
            elif not alike(c.back, o.back, mac, dar):
                # the system asks, the app answers: its answer is a consequence
                out.append(("asked" if kind == "c" else "answer", c, o))
    out.sort(key=lambda v: v[1].at)
    return out


def summary(mac, dar, found):
    n = collections.Counter(v for v, _, _ in found)
    reached = sum(1 for k in mac.by_place if k in dar.by_place)
    return (f"macOS {len(mac.calls)} calls from {len(mac.by_place)} places, Darling {len(dar.calls)} from {len(dar.by_place)}; {reached} places in both; "
            f"{n['answer']} other answers to the same question, {n['lost']} that never came back, {n['raised']} exceptions that Darling doesn't raise, {n['asked']} other questions, {n['never']} places not reached")


def short(back):
    return "nothing: it never came back" if back is None else ", ".join(back)[:220]


def first(mac_path, dar_path, most=12):
    mac, dar = Record(mac_path), Record(dar_path)
    second = Path(str(mac_path).replace(".txt", ".2.txt"))
    found = compare(mac, dar, Record(second) if second.exists() or Path(f"{second}.xz").exists() else None)
    print(summary(mac, dar, found))
    shown = set()
    for verdict, c, o in found:
        if verdict not in ("answer", "lost", "raised") or (c.name, str(c.back)[:40]) in shown or len(shown) >= most:
            continue
        shown.add((c.name, str(c.back)[:40]))
        print(f"\n{len(shown):3}. call {c.at} (thread {c.thread}, at {c.place}): {str(c)[:260]}\n     macOS   {short(c.back)}\n     Darling {short(o.back)}")
    last = next((c for c in reversed(dar.calls) if c.thread == "M"), None)
    if last:
        print(f"\nthe last thing the app did in Darling's first thread: {str(last)[:200]} -> {short(last.back)}")


def lessons(mac_path, again=None):
    """The answers of macOS in the form that teach.h reads; "?" where macOS doesn't say the same twice"""
    mac, two, out = Record(mac_path), Record(again) if again else None, []
    for name, line in mac.kinds.items():
        out.append("\1".join(("K", name, "\t".join(line))))
    for (kind, place), calls in mac.by_place.items():
        if kind not in "mf":
            continue
        asked = collections.defaultdict(list)
        for c in two.by_place.get((kind, place), []) if two else ():
            asked[c.name, tuple(map(plain, c.values))].append(c)
        for c in calls:
            if c.back is None:
                continue
            same_question, holds = asked.get((c.name, tuple(map(plain, c.values)))), True
            if two is not None and same_question and not any(o.back is not None and alike(c.back, o.back, mac, two) for o in same_question):
                holds = False
            out.append("\1".join(("L", f"{place} {c.name}", "".join("\t" + v for v in c.values), "\t".join(c.back) if holds else "?")))
    return "\n".join(out) + "\n"


def questions(mac_path):
    """Lessons that don't name a place. A question that macOS answered in more than one way depends on something that doesn't stand in it: nothing is taught about that"""
    mac, asked = Record(mac_path), collections.defaultdict(list)
    out = ["\1".join(("K", name, "\t".join(line))) for name, line in mac.kinds.items()]
    for c in mac.calls:
        if c.kind not in "mf" or c.back is None or c.values == ["no such method"] or c.back[0].startswith("a new "):
            continue
        if c.kind == "f" or c.values and c.values[0].startswith("self "):
            whom = {""}
        else:
            who = c.who.replace("super ", "")
            plus = "+" if who.startswith("+") else ""
            whom = {plus + who.lstrip("+"), plus + mac.public(who.lstrip("+"))}
        for who in whom:
            asked[f"?{who} {c.name}", "".join("\t" + v for v in c.values)].append(c.back)
    for (name, values), backs in asked.items():
        if all(alike(backs[0], b, mac, mac) for b in backs[1:]):
            out.append("\1".join(("L", name, values, "\t".join(backs[0]))))
    return "\n".join(out) + "\n"


class Taught(Record):
    """A recording of a run that was taught: which answers were wrong"""

    def __init__(self, path):
        super().__init__(path)
        by_number, self.wrong, self.strange, text = {}, [], 0, WHICH.sub("", text_of(path))
        for line in text.split("\n"):
            p = line.split("\t")
            if p[0] in ("m", "f") and len(p) > 4:
                by_number[p[1]] = [p[0], self.place(p[3]), p[4] if p[0] == "m" else "", p[5] if p[0] == "m" else p[4], p[6:] if p[0] == "m" else p[5:], None, None]
            elif p[0] in ("=", "x") and len(p) > 2 and p[1] in by_number:
                by_number[p[1]][5] = "raises " + p[2] if p[0] == "x" else ", ".join(p[2:])
            elif p[0] in ("!", "?") and len(p) > 2 and p[1] in by_number:
                by_number[p[1]][6] = ", ".join(p[2:])
                self.wrong.append((p[0], *by_number[p[1]]))
            elif p[0] == "~":
                self.strange += 1


def public_who(who, record, other=None):
    sign, name = "+" if who.replace("super ", "").startswith("+") else "-", who.replace("super ", "").lstrip("+")
    return sign, (other or record).public(name) if name not in record.kinds else record.public(name)


def faults_of(mac, dar):
    """{fault: [how often, forced?, an example]}: a method (of a public class) or function with one kind of wrong answer"""
    out = {}
    for forced, kind, place, who, name, values, ours, theirs in dar.wrong:
        sign, cls = public_who(who, dar, mac) if kind == "m" else ("", "")
        what = "raises" if (ours or "").startswith("raises") else "nil" if ours in ("nil", "0") else "something" if theirs in ("nil", "0") else "another"
        row = out.setdefault((f"{sign}[{cls} {name}]" if kind == "m" else f"{name}()", what), [0, forced, place, values, ours, theirs])
        row[0] += 1
    return out


def silent(mac, dar):
    """Methods of the app that macOS called and Darling never did"""
    return [c for (kind, place), calls in mac.by_place.items() if kind == "c" and (kind, place) not in dar.by_place for c in calls[:1]]


def faults(mac_path, dar_path, most=40):
    mac, dar = Record(mac_path), Taught(dar_path)
    found, places = faults_of(mac, dar), {k for k in mac.by_place if k[0] != "c"}
    reached = {k for k in dar.by_place if k in places}
    print(f"{len(found)} faults in {len(dar.wrong)} wrong answers; {len(reached)} of the {len(places)} places that macOS's app spoke from were reached; {dar.strange} times it asked something that it never asked on macOS there")
    for (name, what), (n, forced, place, values, ours, theirs) in list(found.items())[:most]:
        print(f"{'' if forced == '!' else '(not given) '}{name} {', '.join(values)[:150]}   [{n}x, {place}]\n     macOS   {theirs[:200]}\n     Darling {(ours or 'nothing')[:200]}")
    missing = silent(mac, dar)
    print(f"\n{len(missing)} methods of the app that macOS called and Darling didn't: " + ", ".join(f"{c.who} {c.name}" for c in missing[:30]))


def worth(mac_folder, dar_folder, most=60):
    a, b = folder(mac_folder), folder(dar_folder)
    apps, example, seen, lines = collections.defaultdict(set), {}, set(), []
    for app in sorted(set(a) & set(b)):
        mac, dar = Record(a[app]), Taught(b[app])
        found = faults_of(mac, dar)
        places = {k for k in mac.by_place if k[0] != "c"}
        lines.append(f"{app:28} {len(found):4} faults, {len(set(found) - seen):4} of them new; reached {len([k for k in dar.by_place if k in places]):5} of {len(places):5} places")
        seen |= set(found)
        for k, row in found.items():
            apps[k].add(app)
            example.setdefault(k, (app, row))
    print("\n".join(lines))
    print(f"\n{len(apps)} faults in {len(lines)} apps, {sum(len(x) > 1 for x in apps.values())} of them in more than one")
    for k, some in sorted(apps.items(), key=lambda x: -len(x[1]))[:most]:
        app, (n, forced, place, values, ours, theirs) = example[k]
        print(f"{len(some):3} apps  {k[0][:100]}   ({', '.join(sorted(some)[:3])})\n         {', '.join(values)[:140]}\n         macOS   {theirs[:160]}\n         Darling {(ours or 'nothing')[:160]}")


FACTS = Path(__file__).resolve().parent / "facts.tsv.xz"
# what belongs to the computer, the moment or the version, and not to macOS
OWN = re.compile(r"operatingSystemVersion|systemUptime|processIdentifier|environment$|mouseLocation|[Ss]creen|visibleFrame|backingScaleFactor|hostName|[Uu]serName|random|hash$|arguments$|bundleIdentifier|MTL|Paravirt|currentThread|isMainThread|UUID|pressedMouseButtons|modifierFlags|[Pp]asteboard|changeCount|timestamp| date$|Date| now$|localeIdentifier|TimeZone|[Pp]ower|thermalState|memory")


CLASS = re.compile(r"<[\w.$]+>")  # which private class an object is of says little


def asked_of(record):
    """{(whom and what, values): answers}, without the place"""
    out = collections.defaultdict(set)
    for c in record.calls:
        if c.kind not in "mf" or c.back is None or c.values == ["no such method"] or c.back[0].startswith("a new ") or OWN.search(c.name):
            continue
        if c.kind == "f" or c.values and c.values[0].startswith("self "):
            who = ""
        else:
            who = c.who.replace("super ", "")
            who = ("+" if who.startswith("+") else "") + record.public(who.lstrip("+"))
        out[f"{who} {c.name}{'()' if c.kind == 'f' else ''}", tuple(plain(v) for v in c.values)].add(tuple(plain(v) for v in c.back))
    return out


def asked_in(path):
    try:
        return asked_of(Record(path))
    except (EOFError, lzma.LZMAError):  # cut off
        return {}


def facts(least=3):
    some, answers = folder("macOS"), collections.defaultdict(lambda: collections.defaultdict(set))
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for app, said in zip(some, pool.map(asked_in, some.values(), chunksize=4)):
            for question, backs in said.items():
                for b in backs:
                    answers[question][b].add(app)
    out = [(len(apps), *q, b) for q, backs in answers.items() if len(backs) == 1 for b, apps in backs.items() if len(apps) >= least and not any("..." in v or v == "?" for v in (*q[1], *b))]
    text = "".join(f"{n}\t{name}\t{chr(1).join(values)}\t{chr(1).join(b)}\n" for n, name, values, b in sorted(out, key=lambda f: (f[1], f[2])))
    FACTS.write_bytes(lzma.compress(text.encode(), preset=9))
    print(f"{len(out)} facts of {len({f[1] for f in out})} methods and functions, from {len(some)} apps")


def known(results, most=60):
    true = {}
    for line in lzma.open(FACTS, "rt", encoding="utf-8"):
        n, name, values, back = line.rstrip("\n").split("\t")
        true[name, tuple(values.split("\1")) if values else ()] = (int(n), tuple(back.split("\1")))
    wrong, right, runs = collections.defaultdict(dict), collections.Counter(), folder(results)
    empty = Record.__new__(Record)
    empty.kinds = {}
    for app, path in runs.items():
        record = Record(path)
        for q, backs in asked_of(record).items():
            if q in true:
                bad = [b for b in backs if not alike([CLASS.sub("<>", v) for v in true[q][1]], [CLASS.sub("<>", v) for v in b], empty, record)]
                right[app] += not bad
                if bad:
                    wrong[q][app] = bad[0]
    total = sum(right.values()) + sum(map(len, wrong.values()))
    print(f"{len(runs)} apps asked {total} times what is known of macOS, {sum(right.values())} answers ({100 * sum(right.values()) / max(total, 1):.1f} %) were macOS's; {len(wrong)} facts are otherwise here")
    methods = collections.defaultdict(list)
    for q, apps in wrong.items():
        methods[q[0]].append((q, apps))
    for name, some in sorted(methods.items(), key=lambda m: -len({a for _, apps in m[1] for a in apps}))[:most]:
        apps = sorted({a for _, x in some for a in x})
        print(f"{len(apps):3} apps, {len(some)} questions  {name}   ({', '.join(apps[:4])})")
        for q, x in some[:2]:
            print(f"         {', '.join(q[1])[:150]}\n             macOS   {', '.join(true[q][1])[:170]}   (in {true[q][0]} apps)\n             Darling {', '.join(next(iter(x.values())))[:170]}")


def folder(path):
    if path == "macOS":  # all recordings in the repository but the blind ones
        reference = Path(__file__).resolve().parent.parent / "farm/reference"
        blind = set((reference / "BLIND").read_text().split("#")[0].split())
        return {p.name.split(".txt")[0]: p for p in sorted(reference.glob("seam-unseen-*/*.txt.xz")) if ".2.txt" not in p.name and p.parent.name.split("-")[-1] not in blind}
    return {p.name.split(".seam.txt")[0].split(".txt")[0]: p for p in sorted(Path(path).glob("*.txt*")) if ".2.txt" not in p.name}


def rank(mac_folder, dar_folder, most=60):
    a, b = folder(mac_folder), folder(dar_folder)
    causes, firsts, example, lines = collections.defaultdict(set), collections.Counter(), {}, []
    for app in sorted(set(a) & set(b)):
        mac, dar = Record(a[app]), Record(b[app])
        second = Path(str(a[app]).replace(".txt", ".2.txt"))
        found = compare(mac, dar, Record(second) if second.exists() else None)
        lines.append(f"{app:28} {summary(mac, dar, found)}")
        begun = False
        for verdict, c, o in found:
            if verdict not in ("answer", "lost", "raised"):
                continue
            who = "+" if c.who.startswith("+") else "-"
            key = (f"{who}[{mac.public(c.who.replace('super ', '').lstrip('+'))} {c.name}]" if c.kind == "m" else c.name)
            causes[key].add(app)
            example.setdefault(key, (app, c, o))
            if not begun:
                firsts[key] += 1
                begun = True
    print("\n".join(lines))
    print(f"\n{len(causes)} methods and functions answer otherwise in {len(lines)} apps")
    for key, apps in sorted(causes.items(), key=lambda k: (-len(k[1]), -firsts[k[0]]))[:most]:
        app, c, o = example[key]
        print(f"{len(apps):3} apps, first in {firsts[key]:2}  {key[:90]}   {', '.join(sorted(apps)[:3])}\n         with {', '.join(c.values)[:140] or 'nothing'}\n         macOS {short(c.back)[:150]}\n         Darling {short(o.back)[:150]}")


def show(path, what):
    r = Record(path)
    for c in r.calls:
        if what in (c.name, c.place) or what in c.place.split("+")[-1:]:
            print(c.at, c.thread, c.place, str(c)[:300], "->", short(c.back))


def small(text):
    """Without what belongs to this computer; the objects numbered in the order in which they turn up"""
    for pattern, word in NOISE[:4]:
        text = pattern.sub(word, text)
    numbers = {}
    return WHICH.sub(lambda m: f"\2{numbers.setdefault(m[0], len(numbers) + 1):x}", text)


def pack(paths):
    for p in paths:
        text = text_of(p)
        text = small(text)
        with lzma.open(f"{p}.xz", "wb", preset=9 | lzma.PRESET_EXTREME) as f:
            f.write(text.encode())
        print(f"{p}.xz", os.path.getsize(p), "->", os.path.getsize(f"{p}.xz"))


def main():
    args = sys.argv[1:]
    if len(args) >= 3 and args[0] == "first":
        first(args[1], args[2], int(args[3]) if len(args) > 3 else 12)
    elif len(args) >= 3 and args[0] == "rank":
        rank(args[1], args[2], int(args[3]) if len(args) > 3 else 60)
    elif len(args) == 3 and args[0] == "show":
        show(args[1], args[2])
    elif len(args) == 2 and args[0] == "questions":
        sys.stdout.write(questions(args[1]))
    elif len(args) in (2, 3) and args[0] == "lessons":
        sys.stdout.write(lessons(*args[1:]))
    elif len(args) >= 3 and args[0] == "faults":
        faults(args[1], args[2], int(args[3]) if len(args) > 3 else 40)
    elif len(args) >= 3 and args[0] == "worth":
        worth(args[1], args[2], int(args[3]) if len(args) > 3 else 60)
    elif args[:1] == ["facts"]:
        facts(int(args[1]) if len(args) > 1 else 3)
    elif len(args) >= 2 and args[0] == "known":
        known(args[1], int(args[2]) if len(args) > 2 else 60)
    elif len(args) >= 2 and args[0] == "wrong":
        worth("macOS", args[1], int(args[2]) if len(args) > 2 else 60)
    elif len(args) >= 2 and args[0] == "pack":
        pack(args[1:])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""hollow.py FACTS ROOT [OVER...]: which documented methods does Darling have in name only? Such a method hides a gap better than a missing one: no name is missing, nothing is logged, the app goes on, and what it asked
for doesn't happen. Reads the machine code of Darling's own libraries (nothing is run): a method is hollow if all it does is to return, with nothing or with zero.

Kinds:  setter  setX: that keeps nothing        action  returns nothing and does nothing        zero  always answers no, 0 or nil
Many methods are meant to be empty, for others to override. Whether one is, Apple's public documentation says ("The default implementation does nothing"): hollow.py --ask looks up each of them, once, and keeps
the answer in DOCS (honest.tsv beside this file): only yes, no or silent, not the text. What is honest that way isn't listed.

OUT=file   a line "-[Class selector]" each, for the witness (mac-suite/suite/witness.m), which tells when an app calls one of them
TSV=file   kind, framework, method, what the documentation says        --needs FOLDER  ranks by the apps that send the message"""
import collections, concurrent.futures, json, os, re, struct, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shape import libraries, senders  # noqa: E402

CPU = {"x86_64": 0x1000007, "arm64": 0x100000C}[os.environ.get("ARCH", "x86_64")]
DOCS = Path(os.environ.get("DOCS", Path(__file__).resolve().parent / "honest.tsv"))
FRAME, END = rb"(?:\x55\x48\x89\xe5)?", rb"(?:\x5d)?\xc3"
EMPTY = {0x1000007: (re.compile(FRAME + END), re.compile(FRAME + rb"(?:\x31\xc0|\x0f\x57\xc0|\x0f\x57\xc9|\x66\x0f\xef\xc0|\x31\xd2|\x45?\x31[\xc0\xd2])+" + END + rb"|" + FRAME + rb"\x48\x89\xf8\x0f\x57\xc0(?:\x0f\x11\x07|\x0f\x11\x47.|\x48\xc7\x47.\x00{4}|\x0f\x29\x07|\x0f\x29\x47.)+" + END)),
         0x100000C: (re.compile(rb"\xc0\x03\x5f\xd6"), re.compile(rb"(?:\x00\x00\x80[\xd2\x52]|\x00\xe4\x00\x2f|\x01\xe4\x00\x2f|\x02\xe4\x00\x2f|\x03\xe4\x00\x2f|\x01\x00\x80\xd2)+\xc0\x03\x5f\xd6"))}[CPU]


def code(path):
    """[(sign, class, selector, its machine code)] of one library, by its own table of names"""
    d = path.read_bytes()
    at = 0
    if d[:4] == b"\xca\xfe\xba\xbe":
        at = next((o for i in range(struct.unpack_from(">I", d, 4)[0]) for c, _, o, _, _ in [struct.unpack_from(">5I", d, 8 + 20 * i)] if c == CPU), None)
    if at is None or struct.unpack_from("<I", d, at)[0] != 0xFEEDFACF or struct.unpack_from("<I", d, at + 4)[0] != CPU:
        return []
    q, segments, table = at + 32, [], None
    for _ in range(struct.unpack_from("<I", d, at + 16)[0]):
        c, size = struct.unpack_from("<2I", d, q)
        if c == 0x19:
            segments.append(struct.unpack_from("<4Q", d, q + 24))  # address, size, place in the file, size there
        elif c == 2:
            table = struct.unpack_from("<4I", d, q + 8)
        q += size
    if not table:
        return []
    names, places = [], []
    for name, sort, _, _, value in struct.iter_unpack("<IBBHQ", d[at + table[0]:at + table[0] + 16 * table[1]]):
        if sort & 0xE0 or sort & 0x0E != 0x0E:
            continue
        places.append(value)
        start = at + table[2] + name
        if d[start:start + 2] in (b"-[", b"+["):
            names.append((value, d[start:d.index(b"\0", start)].decode("utf-8", "replace")))
    places = sorted(set(places))
    after = dict(zip(places, places[1:]))
    out = []
    for value, name in names:
        m = re.match(r"([-+])\[(\w+)(?:\([^)]*\))? ([^\]]+)\]$", name)
        s = next((s for s in segments if s[0] <= value < s[0] + s[3]), None)
        if m and s:
            a = at + s[2] + value - s[0]
            out.append((*m.groups(), d[a:a + min(after.get(value, value + 64) - value, 64)]))
    return out


def ask(key):
    """What the documentation says: yes (meant to be empty, to override, or to answer no by default), no (it promises something), silent (no page)"""
    fw, cls, sel = key
    base = f"https://developer.apple.com/tutorials/data/documentation/{fw.lower()}/{cls.lower()}/"
    # the page's name: selector with (_:) in place of the parts; the index of compat/documented knows it for sure
    for page in PAGES.get(f"{cls} {sel}", []) or [re.sub(r"[^a-z0-9]+", "", sel.lower())]:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(f"https://developer.apple.com/tutorials/data{page}.json" if page.startswith("/") else base + page + ".json", timeout=20) as r:
                    text = " ".join(re.findall(r'"text":"((?:[^"\\]|\\.)*)"', r.read().decode()))
                return "yes" if re.search(r"(?:default|base|superclass|NSObject)[^.]{0,80}(?:implementation|method|version)?[^.]{0,60}(?:does nothing|do nothing|no action|is empty|returns? (?:<\/?\w+>)?(?:false|NO|nil|no|0|zero)\b)|does nothing (?:by|unless|except)|[Ss]ubclass(?:es)? (?:can|may|should|must)[^.]{0,40}override|[Oo]verride this method|for subclasses", text) else "no"
            except urllib.error.HTTPError:
                break
            except OSError:
                time.sleep(2 ** attempt)
    return "silent"


PAGES = {}


def pages():
    """Class and selector -> pages, from the index that compat/documented/documented.py fetched"""
    folder = Path(os.environ.get("LAB", "/srv/lab")) / "scratch/docindex"
    def walk(node, owner):
        for n in node if isinstance(node, list) else []:
            title, path = n.get("title", ""), n.get("path", "")
            here = title.split()[-1] if n.get("type") in ("class", "protocol") and title else owner
            if n.get("type") in ("method", "property", "init", "typeMethod", "instance method", "op") or re.match(r"[-+] ", title):
                PAGES.setdefault(f"{owner} {re.sub(r'^[-+] ', '', title)}", []).append(path)
            walk(n.get("children"), here)
    for f in folder.glob("*.json"):
        try:
            languages = json.loads(f.read_text()).get("interfaceLanguages", {})
        except ValueError:
            continue
        walk(languages.get("occ") or languages.get("swift"), "")


def main():
    args = sys.argv[1:]
    folder = args.pop(args.index("--needs") + 1) if "--needs" in args else None
    asking = "--ask" in args
    args = [a for a in args if not a.startswith("--")]
    if len(args) < 2:
        sys.exit(__doc__)
    facts, needs = json.loads(Path(args[0]).read_text()), senders(folder)
    names = {k: v[0] for k, v in facts["classes"].items()}
    want = {(names.get(o, o), sign, sel): (back, fw) for o, sign, sel, back, _, fw, protocol, _ in facts["methods"] if not protocol}
    libs = libraries(Path(args[1]).resolve(), [Path(a).resolve() for a in args[2:]])
    with concurrent.futures.ProcessPoolExecutor() as pool:
        found = [m for ms in pool.map(code, libs.values(), chunksize=8) for m in ms]
    rows, documented = {}, 0
    for sign, cls, sel, text in found:
        fact = want.get((cls, sign, sel))
        if not fact:
            continue
        documented += 1
        if EMPTY[0].match(text):
            kind = "setter" if re.match(r"set[A-Z]\w*:$", sel) else "action" if fact[0] == "v" else "zero"
        elif EMPTY[1].match(text) and fact[0] != "v":
            kind = "zero"
        else:
            continue
        rows[f"{sign}[{cls} {sel}]"] = (kind, fact[1], cls, sel)
    said = dict(line.split("\t") for line in DOCS.read_text().splitlines()) if DOCS.exists() else {}
    if asking:
        pages()
        todo = [k for k in rows if k not in said]
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for k, v in zip(todo, pool.map(ask, [rows[k][1:] for k in todo])):
                said[k] = v
        DOCS.write_text("".join(f"{k}\t{v}\n" for k, v in sorted(said.items())))
    bad = {k: r for k, r in rows.items() if said.get(k) != "yes"}
    count = collections.Counter(r[0] for r in bad.values())
    print(f"{documented} documented methods found, {len(rows)} of them do nothing, {len(rows) - len(bad)} of those by design; hollow: {len(bad)} ({', '.join(f'{n} {k}' for k, n in count.most_common())})")
    order = sorted(bad.items(), key=lambda b: (-len(needs.get(b[1][3], ())), b[1][1], b[0]))
    if "OUT" in os.environ:
        Path(os.environ["OUT"]).write_text("".join(k + "\n" for k, _ in order))
    if "TSV" in os.environ:
        Path(os.environ["TSV"]).write_text("".join(f"{r[0]}\t{r[1]}\t{k}\t{said.get(k, '?')}\n" for k, r in order))
    by = collections.Counter(r[1] for r in bad.values())
    print("by framework:", ", ".join(f"{f} {n}" for f, n in by.most_common(14)))
    for kind in ("setter", "action", "zero"):
        print(f"\n{kind}:")
        for k, r in [x for x in order if x[1][0] == kind][:int(os.environ.get("TOP", "15"))]:
            print(f"  {len(needs.get(r[3], ())):3} apps  {r[1]:14} {k}  {said.get(k, '')}")


if __name__ == "__main__":
    main()

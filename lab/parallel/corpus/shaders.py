#!/usr/bin/env python3
"""shaders.py METAL FACTS MSLC OUT.tsv: the Metal source that apps carry (read_apps.py keeps it in metal/, outside the repository) through Darling's shader compiler, each different text once.

An app hands Metal a text at run time, and a Mac's compiler takes all of them, so a whole text that fails here is a gap in mslc. Most strings in a program are pieces that it joins first; a text counts as whole when it includes Metal's library, has a kernel, vertex or fragment function, closes every bracket and has no holes for numbers. Only whole ones are judged.
OUT: apps, writer, sha256, bytes, functions, state (piece / right / what mslc said), who. No text of an app is in it. JOBS=4   SECONDS=20 for each"""
import collections, concurrent.futures, json, os, re, subprocess, sys, tempfile, hashlib
from pathlib import Path


def whole(text):
    if "metal_stdlib" not in text or not re.search(r"\b(kernel|vertex|fragment)\b[^;(]*\(|\[\[ *(kernel|vertex|fragment)", text): return False
    bare = re.sub(r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\n])*\"|'(?:\\.|[^'\n])'", " ", text, flags=re.S)
    if re.search(r"%[sd]\b|\$\{|\{\{ *\w+ *\}\}|(?<![\w%])%\d*\$?[sd@]|@\w+@", bare): return False
    ifs = len(re.findall(r"^[ \t]*#[ \t]*if", bare, re.M)) - len(re.findall(r"^[ \t]*#[ \t]*endif", bare, re.M))
    return not ifs and all(bare.count(a) == bare.count(b) for a, b in ("()", "[]")) and (bare.count("{") == bare.count("}") or "#else" in bare or "#elif" in bare)


def clean(data):
    """A text in a program ends at a zero byte; one that isn't text any more ended before"""
    data = data.split(b"\0")[0]
    try: return data.decode()
    except UnicodeDecodeError as e: return data[:e.start].decode()


def said(mslc, text, seconds):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a.metal").write_text(text)
        try: r = subprocess.run([mslc, "-o", d + "/a.spv", d + "/a.metal"], capture_output=True, text=True, timeout=seconds, errors="replace")
        except subprocess.TimeoutExpired: return "hangs"
        if r.returncode == 0: return "right"
        line = ([l for l in (r.stderr + r.stdout).split("\n") if l.strip()] or ["?"])[0]
        return (f"crash {-r.returncode} " if r.returncode < 0 else "") + re.sub(r"^(?:mslc: )?(?:[^ ]*a\.metal:?[\d:]* *)?", "", line)[:220]


def main(metal, facts, mslc, out):
    texts, who = {}, collections.defaultdict(set)
    writer = {}
    for f in Path(facts).glob("*.json"):
        for m in json.loads(f.read_text()).get("metal_source", []): writer[m["sha256"][:12]] = ("/".join(m["writers"]) or "unknown", m.get("functions", 0))
    for p in sorted(Path(metal).glob("*.metal")):
        app, sha = p.stem.rsplit("-", 1); text = clean(p.read_bytes()); key = hashlib.sha256(text.encode()).hexdigest()[:12]
        texts.setdefault(key, (text, writer.get(sha, ("unknown", 0)))); who[key].add(app)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        states = dict(zip(texts, pool.map(lambda k: said(mslc, texts[k][0], int(os.environ.get("SECONDS", "20"))) if whole(texts[k][0]) else "piece", texts)))
    rows = sorted(((len(who[k]), texts[k][1][0], k, len(texts[k][0]), texts[k][1][1], states[k].replace("\t", " "), " ".join(sorted(who[k]))) for k in texts), key=lambda r: (r[5] == "piece", r[1], -r[0]))
    Path(out).write_text("apps\twriter\tsha256\tbytes\tfunctions\tstate\twho\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    full = [r for r in rows if r[5] != "piece"]
    print(f"{len(rows)} different texts of {len(set().union(*who.values()))} apps, {len(full)} of them whole; mslc takes {sum(r[5] == 'right' for r in full)}")
    for w, n in collections.Counter(r[1] for r in full).most_common(): print(f"  {w:24} {sum(r[1] == w and r[5] == 'right' for r in full):3} of {n}")
    causes = collections.defaultdict(set)
    for r in full:
        if r[5] != "right": causes[re.sub(r'"[^"]*"', "_", re.sub(r"\d+", "N", r[5]))[:150]] |= set(r[6].split())
    for c, a in sorted(causes.items(), key=lambda x: -len(x[1])): print(f"{len(a):4} apps  {c}   [{' '.join(sorted(a)[:4])}]")


if __name__ == "__main__":
    if len(sys.argv) != 5: sys.exit(__doc__)
    main(*sys.argv[1:])

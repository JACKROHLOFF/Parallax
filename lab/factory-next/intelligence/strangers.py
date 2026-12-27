#!/usr/bin/env python3
"""strangers.py: the owner's question as a number. "If I download an app tomorrow that none of you has ever seen, how much more likely is it to work because of what you did?"

strangers.py draw ROUND N          N apps that no Darling has ever run and whose recordings from macOS aren't in the repository, drawn by lot into strangers/ROUND.txt. Commit it before anything runs.
strangers.py judge RESULTS...      folders of farm results: how many get how far, and between the first two folders what changed, app by app, with the interval

An app is a stranger once. After its round it may be studied like any other and never counts again; a later round draws new ones.
There is no recording of macOS for them, so only what can be seen without one is judged, and only what genuine macOS itself passes on known apps ("strangers.py judge macos RESULTS" puts it next to them):
  opens                                 a window, or an item in the menu bar                                     macOS 96 % of 71 apps
  no fault                              it never crashed. Started again is no crash: the explorer presses Quit             94 %
  comes through                         both. The one number                                                               90 %
  right letters                         no letter was asked for that the font doesn't have; only of apps with text        100 %
  half of what is tried does something  only of apps in which three things or more could be tried                          78 %
Nothing seen is never a pass. The first version of this measure was void: genuine macOS reached 49 % on it (NOTES.md, 01:45 UTC)."""
import collections, hashlib, json, math, os, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE.parent.parent
LAB = Path(os.environ.get("LAB", "/srv/lab"))
FACTS = ["opens", "no fault", "comes through", "right letters", "half of what is tried does something"]


def git(*args):
    return subprocess.run(["git", "-C", str(DEV), *args], capture_output=True).stdout


def draw(name, n):
    import io, tarfile
    top = git("rev-parse", "--show-prefix").decode().strip()
    ran = {p.stem for p in (LAB / "farm/results").glob("*/*.json")}
    for line in git("rev-list", "--all", "--objects", "--", "farm/results").decode().splitlines():
        blob, _, path = line.partition(" ")
        if path.endswith(".tar.xz"):
            with tarfile.open(fileobj=io.BytesIO(git("cat-file", "blob", blob)), mode="r:xz") as t:
                ran |= {re.sub(r"\.(json|png)$", "", os.path.basename(x)) for x in t.getnames() if x.endswith((".json", ".png"))}
    recorded = {re.sub(r"\..*", "", os.path.basename(p)) for p in git("ls-tree", "-r", "--name-only", "HEAD", "farm/reference").decode().splitlines()}
    blind = set(re.sub("#.*", "", (DEV / "farm/reference/BLIND").read_text()).split())
    kept = {a for f in (DEV / "farm").glob("unseen-*.txt") if f.stem.split("-")[1] in blind for a in f.read_text().split()}
    known = set((DEV / "farm/bench-78.txt").read_text().split())
    before = {a for f in (HERE / "strangers").glob("*.txt") for a in f.read_text().split() if not a.startswith("#")}
    everything = json.loads((LAB / "farm/list.json").read_text())
    free = [a for a in everything if a not in ran | recorded | kept | known | before]
    free.sort(key=lambda a: hashlib.sha256(f"{name} {a}".encode()).hexdigest())
    out = HERE / "strangers" / f"{name}.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(sorted(free[:n])) + "\n")
    (HERE / "strangers" / f"{name}.json").write_text(json.dumps({a: everything[a] for a in sorted(free[:n])}, indent=1) + "\n")
    print(f"{len(free)} strangers left, {min(n, len(free))} drawn into {out.name}")


def explored(r):
    return [f for f in ((r.get("use") or {}).get("explored") or {}).get("functions", []) if f.get("name")]


SAYS_NO = re.compile(r"could ?n[o'’]t|can ?not\b|can['’]t|\bfail(?:ed|ure)|\bunable\b|\berror\b|must quit|will (?:now )?quit|not supported|does ?n[o'’]t support|not support\b|damaged|corrupt|crashed|unexpected|not found", re.I)


def message(r):
    """What an app says that shows nothing but a small window without a title: ("no", its words) when it says that it can't work, ("asks", its words) when it asks something and no one saw what lies behind it, else None.
    Quod Libet's "The file couldn't be opened" had counted as working, and so had three others of ten (26 December). Runs before that day have no words in them: such a window is then only a question to whoever looks."""
    sizes = [w for w in r.get("windows") or [] if len(w) > 1 and len(w[1]) == 4 and w[1][2] > 60 and w[1][3] > 60]; use = r.get("use") or {}
    if (use.get("splash") or {}).get("left"): return "asks", "nothing but the picture of its start, for %d s" % use["splash"]["seconds"]
    if not sizes or not all(not w[0] and w[1][2] <= 560 and w[1][3] <= 330 for w in sizes): return None
    told = re.findall(r"WITNESS message -?\d+ \| (.*)", r.get("log") or "")
    for words in told:
        if SAYS_NO.search(words.rsplit(" | ", 1)[0]): return "no", words
    if (use.get("status") or {}).get("items"): return None  # it lives in the menu bar, and asks something besides
    if any(w.get("title") or not w.get("class", "").endswith("Panel") and w.get("holds", 0) > 3 for w in use.get("windows") or []) and told: return None  # it was answered, and there is a window behind it
    return ("asks", told[-1]) if told else ("asks", "a small window without a title")


def facts(r):
    """What can be said about a run: True, False, or None where there was nothing to see. Only what genuine macOS itself passes ("strangers.py macos" says how well); an app without texts has no right letters, it has none."""
    use, log = r.get("use") or {}, r.get("log", "")
    opens = bool(r.get("windows") or (use.get("status") or {}).get("items"))
    if says := message(r): opens = False if says[0] == "no" else None
    fault = bool(re.search(r"WITNESS fault signal", log)) or (r.get("code") or 0) > 128  # a crash that left no words  # "started again" is no fault: the explorer presses Quit, on macOS too
    did = [bool([d for d in f.get("did", []) if d[0] != "outside"]) for f in explored(r)]
    texts = (use.get("texts") or {}).get("words in the picture", 0) >= 3 or (use.get("texts") or {}).get("count", 0) >= 3
    return dict(zip(FACTS, (opens, not fault, False if fault else opens, log.count("unknown glyph") == 0 if opens and texts else None, sum(did) * 2 >= len(did) if len(did) >= 3 else None)))


def load(folder):
    return {p.stem: json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json")) if not p.stem.startswith(".")}


def ran_at_all(r):
    return "trouble" not in r or "log" in r


def judge(folders):
    runs = [genuine() if str(f) == "macos" else load(f) for f in folders]; both = sorted(set.intersection(*(set(r) for r in runs)))
    left = [a for a in both if not all(ran_at_all(r[a]) for r in runs)]; both = [a for a in both if a not in left]
    print(f"{len(both)} apps that ran in all of them; left out, because one of the runs never took place: {', '.join(left) or 'none'}")
    seen = [{a: facts(r[a]) for a in both} for r in runs]
    print(" " * 40 + "".join(Path(f).name.rjust(18) for f in folders))
    for f in FACTS: print(f.ljust(40) + "".join(f"{sum(x[a][f] is True for a in both):>6} of {sum(x[a][f] is not None for a in both):<3}{sum(x[a][f] is True for a in both) / max(1, sum(x[a][f] is not None for a in both)):>5.0%} " for x in seen))
    if len(folders) == 1: return
    old, new = seen[0], seen[-1]; print(f"\nfrom {Path(folders[0]).name} to {Path(folders[-1]).name}:")
    for f in FACTS:
        won, lost = [a for a in both if old[a][f] is False and new[a][f]], [a for a in both if old[a][f] and new[a][f] is False]
        n, k = len(won) + len(lost), min(len(won), len(lost)); chance = min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
        print(f"  {f}: {len(won)} apps gained, {len(lost)} lost; as uneven as this by chance: {chance:.0%}\n    gained: {' '.join(won)}\n    lost: {' '.join(lost)}")


def genuine():
    sys.path.insert(0, str(DEV / "farm"))
    import against
    return against.genuine()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["draw"] and len(a) == 3:
        draw(a[1], int(a[2]))
    elif a[:1] == ["judge"] and len(a) > 1:
        judge(a[1:])
    else:
        sys.exit(__doc__)

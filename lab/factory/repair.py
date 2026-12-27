#!/usr/bin/env python3
"""repair FRAMEWORK...|all|wanted [N]: finds out what Darling's version of a framework lacks, has macOS say how it should behave, writes that, builds it, and keeps it only if nothing got worse. One command, nothing to do by hand;
what a machine can't find out is told at the end, the most wanted first.

Two judges look at what was written, each against Darling without it: macOS's recorded answers (a method that takes a right answer away goes), and Darling's own tests (blame.py finds the method that makes one fail). What they
find goes into objc/out.tsv, the frameworks are built again without it, and so on until neither has anything to say. RETRY=1 forgets out.tsv for these frameworks first: the rules may be better by now.

  on the Mac            does everything: macOS's own machine answers what was never asked (mac-host/mac), the lab's Linux machine builds and tries
  in the lab, no Mac    does without new answers: builds from what is recorded and saved in this repository (ARCH=x86_64 on an Intel computer)

  wanted N              the N frameworks that the surveyed apps ask most of and that Darling gives least of
  ASK=1 asks macOS again even if there are answers; ASK=0 never. TESTS=0 leaves Darling's own tests out, TESTS=all runs all of them (12 minutes) and not only those that have to do with these frameworks.
  SAVED=1 builds what is saved in objc/written instead of writing it anew.

What is kept: the libraries in PARTS (LAB/parts-dev), the sources in objc/written, macOS's answers in objc/learned, the scores in objc/scores.tsv (Darling by itself: scores-plain.tsv)."""
import collections, hashlib, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OBJC, LEARNED, WRITTEN = HERE / "objc", HERE / "objc/learned", HERE / "objc/written"
SCORES, PLAIN = OBJC / "scores.tsv", OBJC / "scores-plain.tsv"
FINE = HERE / "regress-fine.tsv"  # tests of Darling's that can't pass any more, with the reason: they ask for the empty shell that is no longer there


def say(*w): print(*w, flush=True)


# ---- on the Mac

def on_the_mac(words):
    home = Path(os.environ.get("LAB_MAC") or Path.home() / "Aurora/darling-lab")
    share, host = home / "share", HERE.parent / "mac-host"
    os.environ["SHARE"] = str(share)
    heads = share / "heads"
    sdk = Path(subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True).stdout.strip()).resolve()
    if not heads.exists() or not any(heads.glob("*.json")) or (sdk / "SDKSettings.json").stat().st_mtime > max(f.stat().st_mtime for f in heads.glob("*.json")):
        say("reading macOS's public interfaces...")
        subprocess.run([str(home / "truth/venv/bin/python"), str(OBJC / "heads.py"), str(heads)], check=True)
    names = chosen(words, share)
    lacking = [n for n in names if os.environ.get("ASK") == "1" or not (LEARNED / f"{n}.jsonl.xz").exists()] if os.environ.get("ASK") != "0" else []
    if lacking:
        name = os.environ.setdefault("NAME", "ask")
        if subprocess.run([str(host / "mac"), "sh", "true"], capture_output=True).returncode:
            say("starting macOS's own machine..."); subprocess.run([str(host / "mac"), "up", name], check=True)
        say(f"asking macOS about {', '.join(lacking[:8])}{f' and {len(lacking) - 8} more' if len(lacking) > 8 else ''}...")
        subprocess.run([sys.executable, "-B", str(OBJC / "ask.py"), "mac", *lacking], check=True)
    passed = " ".join(f"{k}={shlex.quote(os.environ[k])}" for k in ("TESTS", "SAVED", "RETRY", "AT_ONCE", "JOBS", "SIDE_BY_SIDE", "TOP") if k in os.environ)
    log = share / "repair.log"
    log.write_text("")
    begin = f"export LAB=/srv/lab; source $LAB/cloud-env.sh; export R D=$R/lab SHARE=/share {passed}; setsid nohup bash -c {shlex.quote('python3 -B $D/factory/repair.py ' + ' '.join(map(shlex.quote, names)) + '; echo ended $?')} > /share/repair.log 2>&1 < /dev/null &"
    subprocess.run([str(host / "lab"), "sh", begin], check=True)
    at = 0
    while True:  # the lab's work goes on by itself, also if nobody listens
        time.sleep(1)
        with log.open("rb") as f: f.seek(at); new = f.read()
        at += len(new)
        text = new.decode("utf-8", "replace")
        if m := re.search(r"^ended (\d+)$", text, re.M): print(text[:m.start()], end="", flush=True); return int(m[1])
        print(text, end="", flush=True)


def chosen(words, share):
    if words[:1] == ["wanted"]: return wanted(share, int((words[1:] or ["10"])[0]))
    if words != ["all"]: return words
    return [f.stem for f in sorted((share / "heads").glob("*.json"))] if (share / "heads").exists() else sorted(f.name.split(".")[0] for f in WRITTEN.glob("*.tar.xz"))


def wanted(share, n):
    """What the apps ask for and Darling lacks (objc/gap.py), by framework: how many apps ask, weighed with how many of macOS's answers are missing"""
    asks = collections.defaultdict(set)
    for line in (share / "gap.tsv").read_text().splitlines()[1:]:
        framework, name, apps = (line.split("\t") + ["", ""])[:3]
        asks[framework] |= set(apps.split())
    done = table(SCORES)
    return sorted(asks, key=lambda f: -len(asks[f]) * (1 - (done[f][0] / max(done[f][1], 1) if f in done else 0)))[:n]


# ---- in the lab

def table(path):
    """{framework: (answers that are macOS's, all, which recording)}"""
    return {r[0]: (int(r[1]), int(r[2]), (r + [""])[3]) for r in (l.split("\t") for l in path.read_text().splitlines()) if len(r) > 2} if path.exists() else {}


def share_of(x): return x[0] / max(x[1], 1)


def ask(parts, names, scores, says=""):
    """How many of macOS's answers these parts give; scores: the file that keeps it; says: which of Darling's answers these are (here-plain.jsonl)"""
    if names: subprocess.run([sys.executable, "-B", str(OBJC / "ask.py"), "here", *names], env={**os.environ, "PARTS": str(parts), "SCORES": str(scores), "SAYS": says}, check=True, stdout=None if os.environ.get("SHOW") else subprocess.DEVNULL)


def copy(a, b):
    shutil.rmtree(b, ignore_errors=True)
    subprocess.run(["cp", "-a", "--reflink=auto", str(a), str(b)], check=True)


START = ["cocotron--appkit-arraycontroller-kvo", "foundation--kvo-key-paths"]


def tests_about(lab, names):
    """Darling's own tests that speak of one of these frameworks or of a class of theirs"""
    from interface import Interface
    i, out = Interface(), []
    own = {c for c, x in i.classes.items() if x["by"] in names and "+" not in c}
    for part in ("cocotron", "foundation", "corefoundation"):
        for f in sorted((lab / f"src/darling-work/src/external/{part}/tests").glob("*.[mc]")):
            text = f.read_text(errors="replace")
            if any(re.search(rf"<{n}/", text) for n in names if n not in ("Foundation", "AppKit", "CoreFoundation")) or set(re.findall(r"\b[A-Z][A-Za-z]+\b", text)) & own: out.append(f"{part}--{f.stem}")
    return out


def assemble(lab, trial, names, saved):
    """([laid down], what was said)"""
    env = {**os.environ, "PARTS": str(trial), "ASK": "0", "FRESH": "1", "AT_ONCE": os.environ.get("AT_ONCE", "5"), "JOBS": os.environ.get("JOBS", "4")}
    said = subprocess.run([sys.executable, "-B", str(OBJC / "assemble.py"), *(["again"] if saved else []), *names], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace").stdout
    with (lab / "scratch/repair-assemble.log").open("a") as f: f.write(said)
    for m in re.finditer(r"^([\w.]+): STOPPED[^\n]*\n?[^\n]*", said, re.M): say("  " + m[0][:400].replace("\n", " "))
    return re.findall(r"^([\w.]+): laid down after", said, re.M), said


def out_table():
    """[[framework, class, ±selector, why]]"""
    f = OBJC / "out.tsv"
    return [l.split("\t") for l in f.read_text().splitlines() if l and l[0] != "#"] if f.exists() else []


def leave_out(rows):
    f = OBJC / "out.tsv"
    f.write_text("# FRAMEWORK, CLASS, method, why the factory leaves it out: the test of Darling's own that fails with it (blame.py), or the answer of macOS's that Darling gave without it (repair.py). RETRY=1 tries them again.\n"
                 + "".join("\t".join(r) + "\n" for r in sorted({tuple(r[:3]): r for r in rows}.values())))


def lost_answers(names):
    """What we wrote where Darling by itself had given macOS's answer and now gives another: [[framework, class, ±selector, why]]"""
    import ask as questions, blame, have
    written, every, out = {(m.cls, sign + sel): m for m in blame.methods(blame.differing()) for sign, sel, _ in m.places}, have.All(os.environ["ARCH"]), {}
    for (c, at), (lost, won, example) in questions.moved(names).items():
        if lost <= won: continue
        cap = at[:1].upper() + at[1:]
        for cls in every.chain(c):
            if hit := {written[cls, s] for s in ("-" + at, "+" + at, f"-is{cap}", f"-set{cap}:") if (cls, s) in written}:
                w, _, macos, ours = example
                for m in hit:
                    for sign, sel, _ in m.places: out[m.cls, sign + sel] = [w, m.cls, sign + sel, f"macOS and Darling without it: {short(macos)}, with it: {short(ours)}"]
                break
    return list(out.values())


def short(x): return re.sub(r"\s+", " ", json.dumps(x, ensure_ascii=False))[:80]


def in_the_lab(names):
    begin = time.monotonic()
    lab = Path(os.environ.get("LAB", "/srv/lab"))
    real, plain, trial = Path(os.environ.get("PARTS") or lab / "parts-dev"), lab / "parts-plain", lab / "parts-trial"
    os.environ.setdefault("BUILD", str(lab / "builds/all95-lab"))
    arch = os.environ.setdefault("ARCH", "x86_64" if os.uname().machine == "x86_64" else "arm64")
    os.environ.update(PARTS=str(trial), PLAIN=str(plain), ARCHS=arch, S=str(lab / "scratch"))  # for the tools that are loaded here
    sys.path[:0] = [str(OBJC), str(HERE)]
    share = Path(os.environ.get("SHARE", "/share"))
    names = chosen(names, share)
    saved = bool(os.environ.get("SAVED") or not (share / "heads").exists())
    recorded = [n for n in names if (LEARNED / f"{n}.jsonl.xz").exists()]
    (lab / "scratch").mkdir(exist_ok=True)
    (lab / "scratch/repair-assemble.log").write_text("")
    # Darling by itself, to compare with; what it answers is asked once for each version of Darling and of the questions
    subprocess.run(["bash", str(HERE / "plain.sh"), str(plain)], check=True, stdout=subprocess.DEVNULL)
    if not (OBJC / "stand-ins.tsv").exists(): subprocess.run([sys.executable, "-B", str(OBJC / "ask.py"), "kinds"], env={**os.environ, "PARTS": str(plain)}, check=True)
    of, note = darling(plain), lab / "factory/objc/asked-plain.json"
    asked = json.loads(note.read_text()) if note.exists() else {}
    if new := [n for n in recorded if asked.get(n) != [version(n), of] or not (lab / f"factory/objc/{n}/here-plain.jsonl").exists()]:
        say(f"asking Darling without the factory what macOS was asked ({len(new)} frameworks)...")
        ask(plain, new, PLAIN, "-plain")
        note.write_text(json.dumps({**asked, **{n: [version(n), of] for n in new}}))
    before, kept = table(PLAIN), table(SCORES)
    if os.environ.get("RETRY"): leave_out([r for r in out_table() if r[0] not in names])
    copy(real, trial)
    say(f"{'building what is saved' if saved else 'writing and building'}: {len(names)} frameworks...")
    laid, said = assemble(lab, trial, names, saved)
    if nothing := re.findall(r"^(\w+): nothing is lacking", said, re.M): say(f"nothing is lacking: {', '.join(nothing[:30])}{f' and {len(nothing) - 30} more' if len(nothing) > 30 else ''}")
    if not laid: say("nothing new was built"); shutil.rmtree(trial, ignore_errors=True); return 1
    trial_scores, now, todo, good = lab / "scratch/scores-trial.tsv", {}, [n for n in laid if n in recorded], True
    trial_scores.unlink(missing_ok=True)
    about = [] if os.environ.get("TESTS") == "0" else None if os.environ.get("TESTS") == "all" else tests_about(lab, laid)
    left = about  # which tests: at first all of them, after a repair those that failed, and all of them again at the end
    for turn in range(10):
        broken = tests(lab, trial, START)  # does anything run at all?
        starts = not broken
        if starts:
            if todo: say(f"asking Darling what macOS was asked ({len(todo)} frameworks)..."); ask(trial, todo, trial_scores); now.update(table(trial_scores))
            broken = tests(lab, trial, left)
        worse, guilty = lost_answers(todo) if starts and todo else [], blame_for(lab, trial, plain, broken) if broken else []
        have = {tuple(r[:3]) for r in out_table()}
        more = [r for r in worse + guilty if tuple(r[:3]) not in have]
        if broken: say(f"{len(broken)} of Darling's own tests fail with it: {', '.join(sorted(broken)[:8])}{' ...' if len(broken) > 8 else ''}")
        if not more:
            good = not broken
            if broken or left is about: break
            left, todo = about, []
            continue
        say(f"{len(more)} methods make something worse and are left out, like {'; '.join(f'{r[2][0]}[{r[1]} {r[2][1:]}] ({r[3][:90]})' for r in more[:3])}")
        leave_out(out_table() + more)
        again = sorted({r[0] if saved else r[0].split(".")[0] for r in more})
        assemble(lab, trial, again, saved)
        todo, left = [n for n in again if n in recorded], sorted(broken)
    if not good:
        say(f"these tests still fail, and no single method is to blame; the parts stay as they were ({trial} has the others):\n  " + "\n  ".join(f"{n}: {w}" for n, w in sorted(broken.items())[:20]))
        return 1
    shorter = [n for n in now if n in kept and kept[n][2] == now[n][2] and share_of(now[n]) < share_of(kept[n]) - 0.002]
    if shorter: say(f"fewer of macOS's answers than the last time: {', '.join(f'{n} ({100 * share_of(kept[n]):.1f} -> {100 * share_of(now[n]):.1f} %)' for n in shorter[:12])}")
    old = lab / "parts-before-repair"
    shutil.rmtree(old, ignore_errors=True)
    real.rename(old); trial.rename(real); shutil.rmtree(old, ignore_errors=True)
    if not saved: subprocess.run([sys.executable, "-B", str(OBJC / "assemble.py"), "save", *laid], env={**os.environ, "PARTS": str(real)}, check=True, stdout=subprocess.DEVNULL)
    if arch == "arm64": SCORES.write_text("".join("\t".join(map(str, (n, *x))) + "\n" for n, x in sorted({**kept, **now}.items())))
    tell(lab, laid, now, before, begin)
    return 0


def version(name):
    """Which recording it is: a new one has other questions, and its scores can't be compared with the old one's"""
    return hashlib.sha256((LEARNED / f"{name}.jsonl.xz").read_bytes()).hexdigest()[:8]


def darling(parts):
    """Which Darling it is, by the libraries that nearly every answer goes through"""
    seen = hashlib.sha256()
    for f in ("CoreFoundation", "Foundation", "AppKit", "QuartzCore", "CoreGraphics", "CoreText", "ImageIO", "CoreData"):
        for x in sorted((parts / f"libexec/darling/System/Library/Frameworks/{f}.framework/Versions").glob(f"[A-Z]/{f}")): seen.update(x.read_bytes())
    return seen.hexdigest()[:12]


def run_tests(lab, tag, parts, only):
    """{test: [ok or FAIL, exit code, seconds, what it said]}"""
    listed, tool = lab / f"scratch/{tag}-tests.txt", str(HERE.parent / "mac-suite/tools/alltests.py")
    if only: listed.write_text("\n".join(only))
    subprocess.run([str(HERE.parent / "cloud/as-lab.sh"), "env", f"JOBS={min(6, max(1, len(only) // 8)) if only else 6}", f"ARCHS={os.environ['ARCH']}", *([f"LIST={listed}"] if only else []), "python3", tool, "run", tag],
                   env={**os.environ, "MACLAB_PARTS": str(parts)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {r[0].rsplit("-", 1)[0]: r[1:] for r in (l.split("\t") for l in (lab / f"scratch/all-{tag}.tsv").read_text(errors="replace").splitlines()) if len(r) > 1}


def tests(lab, trial, some):
    """{test of Darling's own that passes without the factory and fails with it: what it said}. some: which; None: all. What fails is held against Darling without the factory once more"""
    if some == []: return {}
    if some is not START: say(f"running {len(some) if some else 'all'} of Darling's own tests...")
    now, fine = run_tests(lab, "repair", trial, some), {l.split("\t")[0] for l in FINE.read_text().splitlines() if l and l[0] != "#"} if FINE.exists() else set()
    bad = [n for n, r in now.items() if r[0] in ("FAIL", "NONE") and n not in fine]
    if not bad: return {}
    before = run_tests(lab, "repair-plain", lab / "parts-plain", bad)
    return {n: " ".join(now[n][1:])[-200:] for n in bad if before.get(n, ["ok"])[0] == "ok"}


def blame_for(lab, trial, plain, broken):
    """Which of our methods make these tests fail: [[framework, class, ±selector, test]]"""
    say(f"looking for the methods that make {len(broken)} tests fail...")
    result = lab / "scratch/blame.json"
    result.unlink(missing_ok=True)
    said = subprocess.run([str(HERE.parent / "cloud/as-lab.sh"), "env", f"PARTS={trial}", f"PLAIN={plain}", sys.executable, "-B", str(HERE / "blame.py"), *sorted(broken)], capture_output=True, text=True, errors="replace")
    (lab / "scratch/repair-blame.log").write_text(said.stdout + said.stderr)
    return [r for r in json.loads(result.read_text())["methods"] if r[0]] if result.exists() else []


def tell(lab, names, now, before, begin):
    kinds = collections.Counter()
    for n in names:
        try: r = json.loads((lab / f"factory/objc/{n}/report.json").read_text())
        except (OSError, ValueError): r = {}
        kinds.update(r.get("kinds", {}))
        if n in now:
            was = f"{100 * share_of(before[n]):.0f} % of macOS's answers before, " if n in before else ""
            k = r.get("kinds", {})
            if len(names) < 30 or share_of(now[n]) < 0.5: say(f"  {n}: {was}{100 * share_of(now[n]):.0f} % now ({now[n][0]} of {now[n][1]})" + (f"; {sum(k.get(x, 0) for x in ('real', 'constant', 'partly', 'declared'))} methods work, {k.get('open', 0) + k.get('unseen', 0) + k.get('hand', 0)} only say that they aren't written" if k else ""))
    some = [n for n in names if n in now]
    if some:
        total, was = [sum(now[n][k] for n in some) for k in (0, 1)], [sum(before.get(n, (0, 0))[k] for n in some) for k in (0, 1)]
        say(f"{len(some)} frameworks: {100 * total[0] / max(total[1], 1):.1f} % of macOS's {total[1]} answers, {100 * was[0] / max(was[1], 1):.1f} % without the factory; {time.monotonic() - begin:.0f} s")
    if (HERE / "objc/edges.py").exists() and Path(os.environ.get("SHARE", "/share"), "demand").exists():
        say("left to be written by hand, what most apps send first:")
        subprocess.run([sys.executable, "-B", str(OBJC / "edges.py"), *(names if len(names) < 30 else [])], env={**os.environ, "TOP": os.environ.get("TOP", "12"), "FACTS": "0"})


if __name__ == "__main__":
    if not sys.argv[1:]: sys.exit(__doc__)
    sys.exit((on_the_mac if sys.platform == "darwin" else in_the_lab)(sys.argv[1:]))

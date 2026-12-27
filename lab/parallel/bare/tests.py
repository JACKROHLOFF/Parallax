"""tests.py [WORD...]: compiles and runs the self-checking programs that lie in Darling's source (cocotron, foundation, corefoundation, ... : about 2,400) on Darling's own libraries in plain Linux processes; WORD: only those with it in their path. In env.sh's setting (". env.sh").
WORK/tests.tsv: program, result, what it said. Results: ok, fails (it ended by itself, not with 0), ends (a signal), no end (LIMIT seconds, 10), needs (a header or framework that isn't here), skip (needs its script, a real screen or a second program).
FOLDER=... takes programs from another folder, for example tests/ of the project or a lane's guest tests."""
import collections, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import world

TREE, WORK, HERE, T0 = os.environ["TREE"], os.environ["WORK"], os.path.dirname(os.path.abspath(__file__)), time.time()
folders = [os.environ["FOLDER"]] if "FOLDER" in os.environ else [f"{TREE}/src/{d}" for d in "external/cocotron/tests external/cocotron/AppKit/tests external/foundation/tests external/corefoundation/tests external/cfnetwork/tests frameworks/Accessibility/tests frameworks/CoreServices/tests private-frameworks/tests".split()]
AGAIN = os.environ.get("AGAIN"); again = {l.split("\t")[0] for l in open(f"{WORK}/tests.tsv") if l.split("\t")[1] in AGAIN.split(",")} if AGAIN else None  # AGAIN=ends,fails: only what ended so in the last whole run
only = set(open(os.environ["ONLY"]).read().split()) if "ONLY" in os.environ else None  # ONLY=file: exactly the programs that it lists, as tests.tsv names them
programs = sorted(f"{f}/{x}" for f in folders if os.path.isdir(f) for x in os.listdir(f) if x.endswith((".m", ".c", ".mm")) and (only is None or f"{f}/{x}".replace(TREE + "/src/", "") in only) and (again is None or f"{f}/{x}".replace(TREE + "/src/", "") in again) and all(w in f"{f}/{x}" for w in sys.argv[1:]))
OUT = f"{WORK}/tests"; os.makedirs(OUT, exist_ok=True)
LIMIT = os.environ.get("LIMIT", "10")


def run(command, timeout, **k):
    while True:
        try:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **k) as job:
                try: said = job.communicate(timeout=timeout)
                except subprocess.TimeoutExpired as e: raise subprocess.TimeoutExpired(command, timeout, e.stdout and str(e.stdout).encode() if isinstance(e.stdout, str) else e.stdout, e.stderr and str(e.stderr).encode() if isinstance(e.stderr, str) else e.stderr) from None
                finally:  # and whatever it has started
                    try: os.killpg(job.pid, 9)
                    except ProcessLookupError: pass
                return subprocess.CompletedProcess(command, job.returncode, *said)
        except OSError as e:
            if e.errno != 26: raise
            time.sleep(0.02)  # another thread's child still holds the file that was just written


def one(path, more_env={}):
    name = re.sub(r"\W", "_", os.path.relpath(path, folders[0])); text = open(path, errors="replace").read(); stem = path[:path.rindex(".")]
    head = " ".join(re.findall(r"^\s*(?://|\*|/\*)?(.*)", text[:text.find("#i") if "#i" in text else 3000], re.M))
    if re.search(r"-host(\b|-)|-(wayland|x11)$", os.path.basename(stem)) or os.path.exists(stem + ".sh") or re.search(r"^#include <(X11|wayland|dbus|elfcalls)", text, re.M) or not re.search(r"\bmain\s*\(", text): return path, "skip", ""
    flags = re.findall(r"(?<=\s)-(?:fobjc-arc|fno-objc-arc|std=\S+|D\w+(?:=\w+)?|fobjc-weak|ObjC)\b", head)
    if re.search(r"-I ?\S*AppKit/private|private-include|_Private|/private", head + text): flags += [x for fw in os.listdir(f"{TREE}/src/external/cocotron") for x in ["-I" + f"{TREE}/src/external/cocotron/{fw}/private-include"] if os.path.isdir(x[2:])]
    o = f"{OUT}/{name}.o"; ready = [] if not re.search(r"^#(import|include) <AppKit/AppKit.h>", text, re.M) or path.endswith((".mm", ".c")) or "-std" in str(flags) else ["-include-pch", f"{OUT}/arc{int('-fobjc-arc' in flags)}.pch"]
    if not (os.path.exists(o) and os.path.getmtime(o) > max(os.path.getmtime(path), BUILT)):
        for more in ([ready, []] if ready else [[]]):  # with AppKit's header read once for all; a program that doesn't like that gets it the slow way
            r = subprocess.run(["bash", f"{HERE}/guest.sh", path, o, *more, *flags], capture_output=True, text=True, errors="replace")
            if not r.returncode: break
        if r.returncode: return path, "needs", " | ".join([l.split("error: ")[-1] for l in r.stderr.splitlines() if "error" in l][:2])
    p = world.program(f"/Users/bare/bin/{name}", [o], world.more(text))
    try: r = run([p], text=True, errors="replace", timeout=float(LIMIT), stdin=subprocess.DEVNULL, cwd=OUT, env={**os.environ, "HOME": "/Users/bare", **more_env, **({"BARE_TRACE": f"{os.environ['BARE_TRACE']}.{name}"} if "BARE_TRACE" in os.environ else {})})
    except subprocess.TimeoutExpired as e:
        said = ((e.stderr or b"") + (e.stdout or b"")).decode(errors="replace"); return path, "skip" if re.search(r"^(READY|TARGET|frame )", said, re.M) else "no end", " | ".join(said.splitlines()[-3:])
    lines = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if l.strip()]; missing = [l.split()[1] for l in lines if "asked for and not there" in l]
    if r.returncode == 0: return path, "ok", ""
    if re.search(r"^\s*usage: ", "\n".join(lines), re.M | re.I): return path, "skip", "wants arguments"
    telling = [l.strip() for l in lines if re.search(r"FAIL|fail|Assert|exception|bare: (signal|.*called)|unrecognized|is missing", l) and "asked for" not in l][:3] or [l.strip() for l in lines[-3:]]
    if r.returncode < 0 or "bare: signal" in r.stderr: telling += [" < ".join(l.split(" + ")[0].strip() for l in r.stderr.split("bare: signal")[-1].splitlines()[1:] if "(host)" not in l and "0x" not in l)[:160]]
    return path, "ends" if r.returncode < 0 or "bare: signal" in r.stderr else "fails", " | ".join(telling + (["absent: " + " ".join(missing[:4])] if missing else []))


BUILT, EXTRA = 0, {}
for p in programs: EXTRA.update({x: None for x in world.more(open(p, errors="replace").read())})
if EXTRA: subprocess.run([sys.executable, f"{HERE}/cc.py", *sum((world.LATER[x][1] for x in EXTRA), [])], check=True, env={**os.environ, "SHOW": "10"})
for arc in "01":
    h, pch = f"{OUT}/all.h", f"{OUT}/arc{arc}.pch"; open(h, "w").write("#import <AppKit/AppKit.h>\n")
    if any(os.path.exists(f"{WORK}/obj/{x}") and os.path.getmtime(f"{WORK}/obj/{x}") > (os.path.getmtime(pch) if os.path.exists(pch) else 0) for x in ("AppKit_obj",)): subprocess.run(["bash", f"{HERE}/guest.sh", h, pch, "-x", "objective-c-header", *(["-fobjc-arc"] if arc == "1" else [])], check=True)
out = f"{WORK}/tests.tsv" if not sys.argv[1:] and not AGAIN and only is None and "FOLDER" not in os.environ else f"{WORK}/tests-{re.sub(r'[^A-Za-z0-9]+', '-', ' '.join(sys.argv[1:]) or 'some')[:60]}.tsv"; sofar = open(out + ".new", "w")


def told(path):  # what fails as a program of today is asked again as one of 2018 (macOS 10.14's SDK): much of AppKit looks and measures by a program's age, and many tests hold what the older age gets
    path, result, said = one(path)
    if result in ("fails", "ends") and "BARE_SDK" not in os.environ and one(path, {"BARE_SDK": "10.14"})[1] == "ok": result, said = "ok old", "as a program of today: " + said
    sofar.write(f"{path.replace(TREE + '/src/', '')}\t{result}\t{re.sub(r'[\t\n]+', ' ', said)}\n"); sofar.flush(); return path, result, said


with ThreadPoolExecutor(int(os.environ.get("JOBS", os.cpu_count() * 2))) as pool: results = list(pool.map(told, programs))
sofar.close(); open(out, "w").write("".join(sorted(open(out + ".new")))); os.remove(out + ".new")
count = collections.Counter(r[1] for r in results); ran = sum(count[x] for x in ("ok", "ok old", "fails", "ends", "no end"))
kept = os.path.join(HERE, "ok.txt")
if not sys.argv[1:] and not AGAIN and only is None and "FOLDER" not in os.environ and os.environ.get("KEEP"): open(kept, "w").write("".join(sorted(p.replace(TREE + "/src/", "") + "\n" for p, r, _ in results if r.startswith("ok"))))
elif os.path.exists(kept):  # what ran well when ok.txt was written and no longer does
    before = set(open(kept).read().split()); lost = [r for r in results if not r[1].startswith("ok") and r[0].replace(TREE + "/src/", "") in before]
    print(f"{len(lost)} no longer pass" + "".join(f"\n  {r[1]}: {r[0].replace(TREE + '/src/', '')}: {r[2][:300]}" for r in lost[:60]))
print(f"{len(programs)} programs in {time.time() - T0:.0f} s: {ran} ran, {count['ok'] + count['ok old']} ok ({100 * (count['ok'] + count['ok old']) / max(ran, 1):.1f} %, {count['ok old']} of them only as a program of 2018), {count['fails']} fail, {count['ends']} end, {count['no end']} without end; {count['needs']} need something, {count['skip']} skipped. {out}")
if len(programs) < 40 or os.environ.get("SHOW"):
    for path, result, said in results:
        if result not in ("ok", "skip"): print(f"  {result}: {os.path.basename(path)}: {said[:300]}")

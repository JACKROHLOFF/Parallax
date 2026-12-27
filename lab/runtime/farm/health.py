#!/usr/bin/env python3
"""health.py: how do the farm's apps end, where do they fault or hang, and is that Darling's doing? From results that are there already: nothing is run.

    health.py [RUN...] [--json FILE]      RUN: a folder or .tar.xz of a farm run, oldest first (without RUN: farm/results/c84a-*.tar.xz and arm-1). A report of the last run of each app per processor and of all
    health.py --compare OLD NEW [RUN...]  what became worse and better between two runs of the same apps; the further RUNs (and these two) tell which apps change by themselves. Exit 1 with new crashes
    health.py --app APP [RUN...]          one app through all runs and on macOS
    health.py --selftest

--reference PATH (as often as needed): recordings of genuine macOS, default farm/reference/*.tar.xz without the seams. farm.py says how much of an app works; this says how it died, and is stricter: a run counts as "alive" only
if nothing in its log says otherwise. MEASURED here is what the log holds: exit code, signal, stack, stall lines. The level of a cause (runtime, framework...) is read off the library where it shows: a GUESS about where the fix belongs."""
import argparse, collections, json, re, statistics, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FARM = HERE.parent.parent / "farm"
LOOPS = 3  # so often the same fault at the same place: the app isn't going on, it is in a circle
NAMES = {4: "SIGILL", 5: "SIGTRAP", 6: "SIGABRT", 8: "SIGFPE", 9: "SIGKILL", 10: "SIGBUS", 11: "SIGSEGV", 15: "SIGTERM"}


# ---- reading ----

def parse(text):
    """Taking addresses and home folders out of the recordings left lone backslashes in some (farm/reference.py pack); the same repair as in farm/against.py"""
    try: return json.loads(text)
    except ValueError: return json.loads(re.sub(r'\\(?:(["\\/bfnrt]|u[0-9a-fA-F]{4})|)', lambda e: e[0] if e[1] else r"\\", text))


def load(path):
    """{app: result}"""
    path, out, broken = Path(path), {}, []
    def take(name, text):
        if not name.endswith(".json") or name.endswith(".seam.json"): return
        try: r = parse(text)
        except ValueError: broken.append(name); return
        if isinstance(r, dict) and "app" in r: out[r["app"]] = r
    if path.is_dir():
        for p in sorted(path.rglob("*.json")): take(p.name, p.read_text(errors="replace"))
    else:
        with tarfile.open(path) as t:
            for m in t:
                if m.isfile(): take(m.name, t.extractfile(m).read().decode(errors="replace") if m.name.endswith(".json") else "")
    if broken: print(f"{path}: can't be read: {', '.join(broken)}", file=sys.stderr)
    return out


def name_of(path): return Path(path).name.removesuffix(".tar.xz")


# ---- names ----

def lengths(s, i=0):
    """The names in a mangled one: a number, then so many letters"""
    m = re.match(r"\d+", s[i:])
    if not m or m[0][0] == "0": return None, i
    n = int(m[0]); i += len(m[0])
    return (s[i:i + n], i + n) if i + n <= len(s) and n < 200 else (None, i)


def plain(symbol):
    """Readable enough to recognise: SwiftUI.Text.Resolved.append, swift::fatalError. Types of arguments are left out"""
    s = re.sub(r"^_+(?=\$s|\$S|Z[NLS]|R)", "_", symbol).lstrip("_") if re.match(r"_*(\$[sS]|Z[NLS\d]|R[NIC])", symbol) else symbol
    if m := re.match(r"\$[sS](So|s|10Foundation)?", s):
        i, out = m.end(), {"s": ["Swift"], "10Foundation": ["Foundation"]}.get(m[1], [])
        while i < len(s):
            word, j = lengths(s, i)
            if word is None: break
            if not re.fullmatch(r"_[0-9A-F]{32}", word): out.append(word)
            rest = re.match(r"(?:LL)?(?:[VCOPE]|AA)*", s[j:]); i = j + rest.end()
            if not rest[0] and not s[i:i + 3].startswith("33_") and len(out) > 1: break
        return ".".join(out) if len(out) > 1 or m[1] == "So" and out else symbol
    if s.startswith("Z"):
        i, out = re.match(r"Z(?:N[KVr]*|L)?(?:S[ta])?", s).end(), []
        while i < len(s):
            word, j = lengths(s, i)
            if word is None: break
            out.append(word); i = j
            if s[1] != "N": break
        return "::".join(out) or symbol
    if s.startswith("R"):  # Rust: the last names tell enough
        out, i = [], 0
        while i < len(s):
            word, j = lengths(s, i)
            if word and re.fullmatch(r"[A-Za-z_]\w*", word): out.append(word); i = j
            else: i += 1
        return "::".join(out[1:5]) or symbol
    return re.sub(r"^([+-]\[\w+)\([^)]*\)", r"\1", symbol)  # macOS tells the category, Darling mostly has none


# The way things always end, whatever the cause
END = re.compile(r"^_*(?:linux_syscall\w*|dserver_rpc\w*|sys_\w*kill|darling_\w+_syscall|\.std_ret|pthread_kill|abort|abort_message|raise|cxa_\w+|objc_exception_\w+|exceptionPreprocess|objc_msgSend\w*|objc_(?:retain|release|autorelease|storeStrong)\w*"
                 r"|swift_(?:retain|release|bridgeObject\w+)|CFRetain|CFRelease|forwarding___|___forwarding___|forwarding_prep_0___|swift_dynamicCastFailure|dispatch_assert_queue\w*|swift_beginAccess"
                 r"|Swift\._assertionFailure|Swift\.assertionFailure|Swift\._fatalErrorMessage|SwiftUI\.precondition|swift::(?:fatalError\w*|swift_abort\w*|warningv?|swift_dynamicCastFailure|RefCounts.*)|demangling_terminate_handler|objc_terminate|terminate|failed_throw|__terminate"
                 r"|[+-]\[NSException .*|-\[NSAssertionHandler .*|-\[NSObject(?:\(\w+\))? doesNotRecognizeSelector:\]|.*_objc_terminatev?|__cxxabiv1.*|swift_task_\w+|_swift_task_\w+)$")
RUN = re.compile(r"CFRUNLOOP|CFRunLoop|^start$|^_*main$|NSApplicationMain|^-\[NSApplication (?:run|_?nextEvent)|dispatch_client_callout|_NSEventQueue|HIReceiveNext|_pthread_|start_wqthread|thread_start")
LOWER = {"runtime": r"libsystem_\w+|libobjc|libdispatch|libdyld|dyld|libc\+\+\w*|libswiftCore|libswift_Concurrency|libBlocksRuntime|libxpc", "Swift/SwiftUI": r"SwiftUI\w*|SwiftData|libOpenAttributeGraph|libswift\w+|Combine|Observation|AppIntents",
         "graphics": r"Metal\w*|OpenGL|QuartzCore|CoreGraphics|CoreText|IOSurface|RenderBox|libGPU\w*|Iridium|AppleGVA|CoreImage|Skia"}
HARNESS = {"witness", "seam", "touched"}


def library(name): return re.sub(r"\.dylib$", "", name.strip())


def level(lib, own=False):
    if own: return "the app's own code"
    for word, which in LOWER.items():
        if re.fullmatch(which, library(lib)): return word
    return "framework"


FRAME = re.compile(r"^(?:at |   )\s*(\S.*?)\s{2,}(\S.*?)(?:\+(0x)?([0-9a-f]*))?$")


def frames(block, own):
    """[(library, name or "", is it the app's)] from the place of the fault outwards. A return address right behind the end of a function (+0) belongs to the one before it, whose name isn't known: left out."""
    out = []
    lines = block.splitlines()
    if lines and re.match(r"at (?:\S+\s+_?objc_msgSend|\?)", lines[0]):  # nothing was laid on the stack yet: its caller is only on top of it (x86)
        lines[:1] += [re.sub(r"^top of the stack ", "   ", l) for l in lines[1:4] if l.startswith("top of the stack ") and "objc_msgSend" in lines[0]]
    for line in lines:
        if not (m := FRAME.match(line)): continue
        lib, name, _, offset = m.groups()
        if not line.startswith("at ") and offset in ("0", "") and not name.startswith("0x"): continue
        if name.startswith("0x") or name == "_mh_execute_header" or name == "__mh_execute_header": name = ""
        out.append((library(lib), plain(name), own(lib)))
    return out


def telling(stack):
    """(index of the first frame that isn't machinery) or None"""
    return next((i for i, (lib, name, _) in enumerate(stack) if lib not in HARNESS and lib != "?" and not END.match(name) and not (not name and lib.startswith(("libsystem", "libobjc")))), None)


# ---- one run of one app ----

FAULT = re.compile(r"WITNESS fault signal (\d+) at (\S+?)(, not in the first thread)?\n(.*?)(?=WITNESS fault told|WITNESS fault signal|\Z)", re.S)
STEP = re.compile(r"^WITNESS (?:step|does) (.*)$", re.M)
number = lambda s: re.sub(r"0x[0-9a-fA-F]*|\b[0-9a-f]{8,}\b|\d{3,}", "N", s).strip()


def own_names(r):
    """The app's own libraries can't be told from the system's by name alone. The program's is; so is what the log says lies in the .app"""
    log, bundle = r.get("log", ""), set(re.findall(r"/([^/\n:]+)\.app/", r.get("log", "")[:200000]))
    inside = {library(p.rsplit("/", 1)[-1]) for p in re.findall(r"/Applications/[^\n]*?\.app/Contents/[^\n]*?(?=, expected| wants from|\n|\)| in: | which)", log)}
    known = {re.sub(r"\W", "", n.lower()) for n in bundle | {r.get("app", ""), (r.get("bundle") or "").split(".")[-1]}}
    system = re.compile("|".join([*LOWER.values(), r"Foundation|AppKit|CoreFoundation|Carbon|HIToolbox|WebKit|JavaScriptCore|CoreData|AE|Security|IOKit|CFNetwork|AVF\w+|Core\w+|UIFoundation|JavaRuntimeSupport|HIServices|Network|\?"]))
    def own(lib):
        lib = library(lib)
        if system.fullmatch(lib): return False
        short = re.sub(r"\W", "", lib.lower())
        return lib in inside or bool(short) and any(short == k or len(short) > 3 and (k.startswith(short) or short.startswith(k)) for k in known if len(k) > 2) or not re.fullmatch(r"[A-Z]\w+|lib[\w.+-]+", lib) or bool(re.search(r"\.\d", lib)) or lib.startswith(("libawt", "libjvm", "libglib", "libpango"))
    return own


def signature(signal, block, own):
    """{key, level, own check, stack}: the same key means the same place"""
    stack = frames(block, own); i = telling(stack); text = [f"{l} {n or '(no name)'}" for l, n, _ in stack]
    checks = signal in (4, 5, 6)
    names = [n for _, n, _ in stack]
    if any(re.search(r"checkIsolated|isCurrentExecutor", n) for n in names) and any("dispatch_assert_queue" in n for n in names):
        return {"key": "Swift: code of the main actor runs in another thread (dispatch_assert_queue)", "level": "Swift/SwiftUI", "check": True, "stack": text[:12]}
    if any("AccessSet" in n for n in names[:2]):
        return {"key": "libswiftCore swift_beginAccess: the list of open accesses is damaged", "level": "runtime", "check": False, "stack": text[:12]}
    if i is None:
        return {"key": f"{NAMES.get(signal, signal)} without a stack that says where", "level": "unknown", "check": checks, "stack": text[:12]}
    lib, name, mine = stack[i]
    if mine:
        out = next(((l, n) for l, n, o in stack[i + 1:] if not o and n and not RUN.search(n) and l not in HARNESS and not END.match(n) and not n.startswith("$s")), None)
        what = "stops itself" if checks else "bad memory access"
        return {"key": f"{lib}: {what} in its own code ({name or 'no name'}" + (f", called by {out[0]} {out[1]})" if out else ")"), "level": level(lib, True), "check": checks, "stack": text[:12]}
    return {"key": f"{lib} {name or '(no name)'}", "level": level(lib), "check": checks, "stack": text[:12]}


def said(r, log, own):
    """What the loader or the runtime says about the end, where it says something: [(position, signature)]"""
    out = []
    for m in re.finditer(r"(?:abort_with_payload: reason: |dyld: |dyld\[\d*\]: )(?:[^\n]*\n)??(?:(Darling doesn't have this function yet)|(Symbol not found)|(Library not loaded)): (\S+)([^\n]*(?:\n[^\n]*){0,3})", log):
        rest = m[5]; by = re.search(r"[Rr]eferenced from:? (?:<[^>]*> )?(.+?)(?:, expected|\n|$| \(which)", rest)
        kind = "function called that isn't there" if m[1] else "name missing at the start" if m[2] else "library missing"
        ours = by and re.search(r"/(witness|seam|touched)\.dylib", by[1])
        what = m[4] if m[3] else plain(m[4]) if plain(m[4]) != m[4] else m[4]
        out.append((m.start(), {"key": f"{'THE HARNESS: ' + by[1].split('/')[-1] + ': ' if ours else ''}{kind}: {what}", "level": "harness" if ours else "missing symbol", "check": True, "stack": [], "symbol": m[4]}))
    for m in re.finditer(r"Terminating app due to uncaught exception '([^']*)', reason: '(.*?)'(?:, stack: \(|\n|$)((?:\n\s+\"?\d+ .*)*)", log):
        lines = [re.match(r'\s*"?\d+\s+(.+?)\s{2,}\S+ (.*?)(?: \+ \d+)?"?,?$', l) for l in m[3].splitlines() if l.strip()]
        stack = [(library(x[1]), "" if x[2] == library(x[1]) else plain(x[2]), own(x[1])) for x in lines if x]; i = telling(stack); lib, name, mine = stack[i] if i is not None else ("", "", True)
        reason = number(m[2])[:110]; missing = re.search(r"([+-]\[\S+ \S+\]): unrecognized selector", m[2])
        out.append((m.start(), {"key": f"method missing: {missing[1]}" if missing else f"exception nobody caught: {reason}" + (f" ({lib} {name})" if lib and name else ""), "level": "missing symbol" if missing else level(lib, mine) if lib else "unknown", "check": True, "stack": [f"{l} {n}" for l, n, _ in stack][:12]}))
    for m in re.finditer(r"NSForwarding: warning: object \S+ of class '(\S+)' does not implement .*-- abort(?:\nUnrecognized selector ([+-]\[.*?\]))?", log):
        out.append((m.start(), {"key": f"message to a class that takes none: {m[2] or m[1]}", "level": "runtime", "check": True, "stack": []}))
    return out


def faults(r, log, own):
    """All that were told: [(position, signal, in the first thread, signature)], the same place in a row counted by the caller"""
    return [(m.start(), int(m[1]), not m[3], signature(int(m[1]), m[4], own)) for m in FAULT.finditer(log)]


def waits(r, own):
    """Alive without a window: where does its first thread wait? Only a stack that begins with that thread counts (the end of a long one doesn't)"""
    text = r.get("callers") or ""
    if "WITNESS fault" in text or not text: return None
    if "\nTHREAD [" in text: text = "at " + text.split("\nTHREAD [", 1)[1].partition("\n")[2].split("\nTHREAD [")[0].lstrip()
    elif "\nat " in text: text = text[text.rfind("\nat ") + 1:]
    else: return None
    stack = [(l, re.sub(r"^_(?=[_A-Za-z$])", "", n), o) for l, n, o in frames(text, own)]; names = [n for _, n, _ in stack]
    if any(l == "witness" and "fault" in n for l, n, _ in stack[:8]): return "stuck in the witness's fault handler"
    lock = next((i for i, n in enumerate(names[:14]) if re.search(r"mutex\w*_lock|mutexwait|ulock_wait|semaphore_wait|cvwait|firstfit", n)), None)
    if lock is not None:
        i = next((i for i, (l, n, o) in enumerate(stack) if i > lock and not o and n and not l.startswith("libsystem") and not END.match(n)), None)
        asked = next((n for l, n, o in stack[(i or 0) + 1:] if re.search(r"order|makeKey|run|Modal|display$", n) and not o and not RUN.search(n)), "")
        return f"the first thread waits for a lock, inside {stack[i][0]} {stack[i][1]}" + (f" that {asked} called" if asked else "") if i is not None else "the first thread waits for a lock"
    if any("CFRunLoopRun" in n or "nextEvent" in n for n in names): return "waits for events, no window"
    return "the first thread is in " + next((f"{l} {n}" for l, n, _ in stack if n and not END.match(n)), "?")


def stalls(log):
    """[(ms, the step that was last told before)]. The line comes when the wait is over, and a wait without an end has none: such an app is under `silent`."""
    out, step = [], "opening"
    for m in re.finditer(r"^.*?WITNESS (?:(?:step|does) ([^\n]*)|stall (\d+) ms)", log, re.M):
        if m[1] is not None: step = re.sub(r"/\S+", "FILE", m[1])[:80]
        else: out.append((int(m[2]), step))
    return out


def look(r):
    """The health of one app in one run"""
    out = {"app": r.get("app"), "code": r.get("code"), "alive at first": r.get("alive"), "windows": len(r.get("windows") or [])}
    mac = "on" in r
    if "log" not in r or "alive" not in r or r.get("code") == 126 and mac: return out | {"outcome": "no run", "why": str(r.get("trouble", ""))[:100]}
    log, own, code = r["log"], own_names(r), r.get("code") or 0
    parts = log.split("[started again]"); last = parts[-1]; use = r.get("use") or {}; step = (STEP.findall(last) or ["opening"])[-1]
    ended = (use.get("commands") or {}).get("ended by"); quit = (r.get("steps") or {}).get("quit")
    told = [(p, s, first, sign) for part in parts for p, s, first, sign in faults(r, part, own)]
    counts = collections.Counter((s, first, sign["key"]) for _, s, first, sign in told)
    out |= {"quit": quit, "first window": r.get("first window"), "stalls": stalls(log), "faults": sum(counts.values()), "log cut": "\n[...]\n" in log or mac and len(log) >= 20000, "menu bar only": bool(r.get("menu bar only"))}
    out["silent"] = [w for w, on in (("the witness got no answer", use.get("trouble") == "the witness doesn't answer"), ("no answer after a document", (use.get("document") or {}).get("result") == "no answer"),
                                     ("a function holds it", any(f.get("held") for f in (use.get("explored") or {}).get("functions", []))), ("stopped answering", "the app stopped answering" in str((use.get("commands") or {}).get("wrong")))) if on]
    final_told, final_said = faults(r, last, own), said(r, last, own)
    when = "at the start" if not r.get("alive") else "in use"
    if when == "in use": out["step"] = re.sub(r": -?\d+$", "", ended) if ended else use.get("ended in") or step
    fell = code > 0 or mac and quit is None and bool(final_told or final_said) and r.get("code") is not None or mac and not r.get("alive") and bool(final_said or final_told)
    # macOS's exit code is always 0 or none (mac_look.py, Job.poll), so there only the log tells of a death
    circle = [(n, k) for k, n in counts.items() if n >= LOOPS]
    words = re.findall(r"(?:Fatal error: |Failed to look up symbolic|Could not cast value)[^\n]*", last)
    if words and (fell or circle): out["it said"] = number(words[-1])[:160]
    if fell and not (circle and 0 < code <= 128):
        signal = code - 128 if code > 128 else final_told[-1][1] if final_told else 0
        best = final_said[-1][1] if final_said and (signal in (0, 6, 9) or mac) else next((t[3] for t in reversed(final_told) if t[3]["level"] != "unknown"), final_told[-1][3]) if final_told else None
        if not final_told and code and code <= 128 and not final_said:
            line = next((l for l in reversed(last.splitlines()) if l.strip() and not l.startswith(("WITNESS", "dyld", "STUB", " ", "\t"))), "")
            best = {"key": f"ends itself with {code}: {number(line)[:110]}", "level": "graphics" if re.search(r"wgpu|metal|opengl|gpu", line, re.I) else "unknown", "check": True, "stack": []}
            out["outcome"] = "ends itself"
        elif signal == 9 and not best: out["outcome"] = "killed from outside"  # nothing in the log: the limit on memory, or the time
        elif best and best["level"] in ("missing symbol", "harness"): out["outcome"] = best["level"]
        else: out["outcome"] = "abort" if signal == 6 else "crash"
        best = best or {"key": f"{NAMES.get(signal, signal)} and nobody told where", "level": "unknown", "check": signal in (4, 5, 6), "stack": []}
        return out | {"when": when, "signal": NAMES.get(signal, signal or None), "signature": best["key"], "level": best["level"], "own check": best["check"], "stack": best["stack"]}
    if circle:
        n, (signal, first, key) = max(circle, key=lambda c: (c[1][1], c[0])); sign = next(s for _, sg, f, s in told if (sg, f, s["key"]) == (signal, first, key))
        return out | {"outcome": "fault loop" if first else "faults in another thread", "times": n, "when": when, "signal": NAMES.get(signal, signal), "signature": key, "level": sign["level"], "own check": sign["check"], "stack": sign["stack"]}
    if not r.get("alive"):
        return out | {"outcome": "ends with 0 at the start" if r.get("code") == 0 else "never came up"}
    if told: out["survived"] = sorted({s["key"] for *_, s in told})
    if quit is None and r.get("code") == 0: return out | {"outcome": "ends with 0 in use"}
    if not r.get("windows"):
        out["waits"] = waits(r, own)
        if out["waits"] and "lock" in out["waits"]: return out | {"outcome": "hang", "when": "at the start", "signature": out["waits"], "level": "framework", "own check": False, "stack": []}
        if "status" not in use and not out["menu bar only"]: return out | {"outcome": "alive, no window"}
    if use.get("trouble") == "the witness doesn't answer": return out | {"outcome": "alive, never looked into"}  # as often on macOS: a program without NSApplication, or one that the witness isn't in. Neither good nor bad
    return out | {"outcome": "alive"}


BAD = {"crash", "abort", "missing symbol", "harness", "ends itself", "killed from outside", "fault loop", "hang", "never came up"}
fine = lambda h: h["outcome"] == "alive" or h["outcome"] == "alive, never looked into" and h["windows"] > 0  # everything else (ends with 0, alive without a window, faults in another thread) is neither: said, never counted as good


# ---- against macOS ----

def genuine(paths):
    """{app: [health of each recording]}"""
    out = collections.defaultdict(list)
    for p in paths:
        for app, r in load(p).items():
            h = look(r); h["run"] = name_of(p)
            if h["outcome"] != "no run": out[app].append(h)
    return out


def verdict(h, there):
    """Is it Darling's? Only the same app on macOS may say so"""
    if not there: return "no recording of it on macOS: can't tell"
    ran = [t for t in there if t["outcome"] not in BAD]
    if not ran: return "ends badly on macOS too"
    if h.get("signature") and any(t.get("signature") == h["signature"] or h["signature"] in t.get("survived", []) for t in there): return "the same fault on macOS"
    whole = "" if len(ran) == len(there) else f" (in {len(ran)} of {len(there)} recordings)"
    return ("fine on macOS" if any(fine(t) for t in ran) else f"on macOS: {ran[0]['outcome']}") + whole


def groups(runs, mac):
    """{signature: {level, apps: {app: [run]}, verdicts}} over all given runs"""
    out = {}
    for tag, apps in runs.items():
        for app, h in apps.items():
            if not h.get("signature"): continue
            g = out.setdefault(h["signature"], {"level": h["level"], "own check": h["own check"], "apps": collections.defaultdict(list), "outcomes": collections.Counter(), "macOS": {}, "it said": h.get("it said"), "stack": h["stack"]})
            g["it said"] = g["it said"] or h.get("it said"); g["apps"][app].append(tag); g["outcomes"][h["outcome"]] += 1; g["macOS"][app] = verdict(h, mac.get(app, []))
    return dict(sorted(out.items(), key=lambda g: (-len(g[1]["apps"]), -sum(g[1]["outcomes"].values()), g[0])))


def spread(ratios):
    r = sorted(ratios); n = len(r)
    return {"n": n, "median": round(statistics.median(r), 2), "quarter": round(r[n // 4], 2), "three quarters": round(r[min(3 * n // 4, n - 1)], 2), "above 2x": sum(x > 2 for x in r), "below half": sum(x < 0.5 for x in r)} if r else {"n": 0}


def startup(apps, mac, others=()):
    """The first window here and on macOS, the same app; and how far two runs of the same app on the same side lie apart, without which the first number says nothing"""
    pairs, only = {}, {"only here": [], "only on macOS": []}
    for app, h in sorted(apps.items()):
        if h["outcome"] == "no run" or app not in mac: continue
        there = [t["first window"] for t in mac[app] if t.get("first window")]; here = h.get("first window")
        if there and here: pairs[app] = (here, round(statistics.median(there), 2))
        elif there or here: only["only here" if here else "only on macOS"].append(app)
    fold = lambda a, b: max(a, b) / min(a, b)
    twice = [fold(*w[:2]) for t in mac.values() if len(w := [x["first window"] for x in t if x.get("first window")]) > 1]
    again = [fold(h["first window"], o[a]["first window"]) for o in others for a, h in apps.items() if h.get("first window") and o.get(a, {}).get("first window")]
    return {"ratio": spread([a / b for a, b in pairs.values()]), "apps above 2x": {a: p for a, p in pairs.items() if p[0] / p[1] > 2}, "two macOS recordings of one app, larger by smaller": spread(twice), "two Darling runs of one app, larger by smaller": spread(again), **only, "pairs": pairs,
            "gone again": [a for a, h in apps.items() if h.get("first window") and not h["windows"]]}


# ---- telling ----

def short(names, most=6): return ", ".join(sorted(names)[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def report(runs, mac, chips):
    data = {"runs": {}, "macOS": {"apps": len(mac), "recordings": sum(map(len, mac.values())), "outcomes": collections.Counter(h["outcome"] for t in mac.values() for h in t)}, "signatures": {}}
    print(f"macOS: {data['macOS']['recordings']} recordings of {len(mac)} apps that got to a run: " + ", ".join(f"{n} {k}" for k, n in data["macOS"]["outcomes"].most_common()))
    names = list(runs)
    for i, (tag, apps) in enumerate(runs.items()):
        ran = {a: h for a, h in apps.items() if h["outcome"] != "no run"}; c = collections.Counter(h["outcome"] for h in ran.values())
        paired = {a: h for a, h in ran.items() if any(fine(t) for t in mac.get(a, []))}
        data["runs"][tag] = {"processor": chips[tag], "apps": len(apps), "ran": len(ran), "outcomes": c, "paired with a recording that is fine on macOS": len(paired), "of these bad here": sorted(a for a, h in paired.items() if h["outcome"] in BAD), "health": apps}
        print(f"\n{tag} ({chips[tag]}): {len(ran)} of {len(apps)} got to a run: " + ", ".join(f"{n} {k}" for k, n in c.most_common()) + f"\n  fine on macOS: {len(paired)}, of these bad here: {len(data['runs'][tag]['of these bad here'])}")
        masked = [a for a, h in ran.items() if h["alive at first"] and h["outcome"] in ("fault loop", "hang")]
        print(f"  farm_look.py says alive, but it is in a fault loop or hangs: {len(masked)}: {short(masked, 12)}"); data["runs"][tag]["masked"] = masked
        s = startup(ran, mac, [runs[t] for t in names[:i] if chips[t] == chips[tag]][-1:]); data["runs"][tag]["startup"] = s
        if s["ratio"]["n"]: print(f"  first window, Darling by macOS: median {s['ratio']['median']} (half of them {s['ratio']['quarter']} to {s['ratio']['three quarters']}, n={s['ratio']['n']}), above 2x: {s['ratio']['above 2x']} {short(s['apps above 2x'])}; only on macOS a window: {len(s['only on macOS'])}"
                              f"\n    for scale, the larger by the smaller of two runs of one app: macOS median {s['two macOS recordings of one app, larger by smaller'].get('median')} (n={s['two macOS recordings of one app, larger by smaller']['n']}), Darling, this run and the one before, {s['two Darling runs of one app, larger by smaller'].get('median')} (n={s['two Darling runs of one app, larger by smaller']['n']})")
        long = {a: max(h["stalls"]) for a, h in ran.items() if h.get("stalls")}; mine = {a for a in long if a in mac and not any(t.get("stalls") for t in mac[a])}
        data["runs"][tag]["stalls"] = {a: {"longest ms": ms, "last step": step, "macOS": "also" if a in mac and a not in mine else "never" if a in mine else "no recording"} for a, (ms, step) in long.items()}
        print(f"  stalls over 1.5 s: {len(long)} apps, {len(mine)} of them never on macOS: " + "; ".join(f"{a} {long[a][0]} ms ({long[a][1]})" for a in sorted(mine, key=lambda a: -long[a][0])[:6]))
        silent = {a: h["silent"] for a, h in ran.items() if h.get("silent")}; print(f"  no answer at some step (writes no stall line): {len(silent)}: {short(silent, 10)}")
    all_ = groups(runs, mac)
    print("\nwhere they end or hang, over all runs, by the number of apps:")
    for key, g in all_.items():
        good = sum(v.startswith("fine on macOS") for v in g["macOS"].values())
        data["signatures"][key] = {**g, "fine on macOS": good}
        print(f"  {len(g['apps']):2} apps {sum(g['outcomes'].values()):3} runs  [{g['level']}{', a check of its own' if g['own check'] else ''}; {good} of {len(g['apps'])} fine on macOS]  {key[:170]}\n{'':20}{short(g['apps'], 8)}   {', '.join(f'{n} {k}' for k, n in g['outcomes'].items())}" + (f"\n{'':20}said: {g['it said']}" if g["it said"] else ""))
    kinds = collections.defaultdict(set)
    for g in all_.values(): kinds[g["level"]] |= set(g["apps"])
    data["levels"] = {k: sorted(v) for k, v in sorted(kinds.items(), key=lambda k: -len(k[1]))}
    print("\nby level (an app may be in several): " + "; ".join(f"{k}: {len(v)} apps" for k, v in data["levels"].items()))
    data["restless"] = restless(runs, chips); tell_restless(data["restless"])
    return data


def state(h): return None if h is None or h["outcome"] == "no run" or h["outcome"] == "harness" else "bad" if h["outcome"] in BAD else "ok"


def restless(runs, chips):
    """{processor: {app: [states in order]}} of apps that change more than once: no trend, so one more run proves nothing. One change alone may be a repair, a regression or chance; two runs can't tell."""
    out = {}
    for chip in dict.fromkeys(chips.values()):
        for app in sorted({a for t, r in runs.items() if chips[t] == chip for a in r}):
            row = [(t, runs[t][app]["outcome"], s) for t in runs if chips[t] == chip and (s := state(runs[t].get(app)))]
            if sum(a[2] != b[2] for a, b in zip(row, row[1:])) > 1: out.setdefault(chip, {})[app] = [f"{t}: {o}" for t, o, _ in row]
    return out


def tell_restless(r):
    for chip, apps in r.items():
        print(f"\nno clear trend on {chip} (changes more than once): {len(apps)}")
        for a, row in apps.items(): print(f"  {a}: {', '.join(row)}")


def compare(old, new, before, now, mac, runs, chips):
    out = {"old": old, "new": new, "worse": [], "better": [], "bad otherwise": [], "not comparable": []}; moving = {a for x in restless(runs, chips).values() for a in x}
    for app in sorted(set(before) | set(now)):
        a, b = before.get(app), now.get(app); s, t = state(a), state(b)
        if not s and not t: continue
        if not s or not t: out["not comparable"].append(app); continue
        line = {"app": app, "before": a["outcome"], "now": b["outcome"], "signature": (b if t == "bad" else a).get("signature"), "macOS": verdict(b, mac.get(app, [])), "unsteady": app in moving}
        if s != t: out["worse" if t == "bad" else "better"].append(line)
        elif t == "bad" and a.get("signature") != b.get("signature"): out["bad otherwise"].append(line | {"signature": f"{a.get('signature')}  ->  {b.get('signature')}"})
    for word in ("worse", "better", "bad otherwise"):
        print(f"\n{word}: {len(out[word])}")
        for l in out[word]: print(f"  {l['app']}: {l['before']} -> {l['now']}{'  [UNSTEADY over the runs]' if l['unsteady'] else ''}; {l['macOS']}\n      {(l['signature'] or '')[:220]}")
    print(f"\na result in only one of the two, says nothing: {len(out['not comparable'])}: {short(out['not comparable'], 12)}")
    if chips[old] != chips[new]: print("NOT the same kind of processor: a difference may be that")
    tell_restless(restless(runs, chips))
    return out


# ---- made-up logs ----

def selftest():
    frame = lambda *f: "".join(("at " if i == 0 else "   ") + f"{l}  {n}\n" for i, (l, n) in enumerate(f))
    fault = lambda s, *f, other="": f"\nWITNESS fault signal {s} at 0{other}\n{frame(*f)}WITNESS fault told\n"
    end = [("libsystem_kernel.dylib", "linux_syscall+0x9"), ("libsystem_c.dylib", "abort+0x6b"), ("libswiftCore.dylib", "_ZN5swift10fatalErrorEjPKcz+0x7b"), ("libswiftCore.dylib", "_ZN5swift8warningvEjPKcPc+0"), ("libswiftCore.dylib", "_ZN5swift26ResolveAsSymbolicReferenceclENS_8Demangle+0x101")]
    base = {"app": "toy", "alive": True, "windows": [["w", [0, 0, 400, 300]]], "steps": {"quit": "ended with 0"}, "code": 0, "first window": 1.0, "log": ""}
    def case(name, want, **k):
        got = look({**base, **k}); bad = {w: (v, got.get(w)) for w, v in want.items() if (v not in str(got.get(w)) if isinstance(v, str) else got.get(w) != v)}
        print(("ok   " if not bad else "WRONG"), name, bad or ""); return not bad
    dead = {"alive": False, "windows": [], "steps": {}, "first window": None}
    trap = fault(4, ("Toy", "0x197ff"), ("AppKit", "-[NSMenu performActionForItemAtIndex:]+0xd2"))
    good = [
        case("a good app", {"outcome": "alive"}),
        case("a loop that the time ends", {"outcome": "fault loop"}, **dead, code=1, log=trap * 5 + "\nWITNESS fault signal 4 at 0\nat Toy  0x"),
        case("Swift's own check", {"outcome": "abort", "signature": "swift::ResolveAsSymbolicReference", "level": "runtime", "own check": True, "when": "at the start"}, **dead, code=134, log=fault(6, *end)),
        case("a name missing in a call; 137 is dyld's", {"outcome": "missing symbol", "signature": "os.Logger.isEnabled"}, **dead, code=137, log="abort_with_payload: reason: Darling doesn't have this function yet: _$s2os6LoggerV9isEnabled4typeSb (referenced from /Applications/Toy.app/Contents/MacOS/Toy, expected in /usr/lib/swift/libswiftos.dylib); code: 9\n" + fault(6, ("?", "0x7f09"), ("Toy", "0x5cbac"))),
        case("the harness's own fault", {"outcome": "harness", "signature": "witness.dylib"}, **dead, code=134, log="dyld: Symbol not found: _NSApp\n  Referenced from: /tmp/witness-toy/witness.dylib\n  Expected in: flat namespace\n"),
        case("killed and nobody says why", {"outcome": "killed from outside"}, steps={}, code=137),
        case("one fault again and again isn't alive", {"outcome": "fault loop", "times": 9, "level": "the app's own code"}, steps={"quit": "goes on"}, code=None, log=trap * 9),
        case("faults in another thread", {"outcome": "faults in another thread"}, log=fault(11, ("libobjc.A.dylib", "objc_msgSend+0x29"), ("CoreText", "CTFontGetBoundingRectsForGlyphs+0x6a"), other=", not in the first thread") * 4),
        case("a fault that it got over", {"outcome": "alive", "faults": 1}, log=trap),
        case("a crash in use says the step", {"outcome": "crash", "step": "Edit > Paste [paste:]", "when": "in use"}, steps={}, code=139, use={"commands": {"ended by": "Edit > Paste [paste:]: 139"}}, log=fault(11, ("AppKit", "-[NSTextView paste:]+0x20"))),
        case("an exception, by who threw it", {"outcome": "abort", "signature": "cannot create data from nil url (Foundation -[NSData initWithContentsOfURL:options:error:])", "level": "framework"}, **dead, code=134, log="Terminating app due to uncaught exception 'NSException', reason: 'cannot create data from nil url', stack: (\n    1   CoreFoundation                      0x00007f00b8ac3d00 __exceptionPreprocess + 96,\n    5   Foundation                          0x00007f00b86c5e94 -[NSData(NSData) initWithContentsOfURL:options:error:] + 244,\n)\n" + fault(6, end[0])),
        case("ends itself", {"outcome": "ends itself", "level": "graphics"}, **dead, code=1, log="Error: Wgpu(RequestDeviceError(Lost))\n"),
        case("macOS: exit code 0 says nothing, the log does", {"outcome": "crash"}, **dead, on="27", code=0, log=fault(5, ("Toy", "0x1"))),
        case("a lock in the first thread", {"outcome": "hang", "signature": "-[NSView displayRectIgnoringOpacity:] that -[NSWindow orderWindow:relativeTo:] called"}, windows=[], steps={"quit": "goes on"}, code=None, callers="x\nat libsystem_kernel.dylib   _linux_syscall+0x9\n   libsystem_pthread.dylib     __pthread_mutex_firstfit_lock_slow+0xe9\n   Toy     __mh_execute_header+0x1\n   AppKit      -[NSView displayRectIgnoringOpacity:]+0x5b8\n   AppKit      -[NSWindow orderWindow:relativeTo:]+0x318\n"),
        case("ended by itself with 0 isn't good", {"outcome": "ends with 0 in use"}, steps={}),
    ]
    h = lambda o, s=None: {"app": "x", "outcome": o, "signature": s, "level": "", "own check": False, "stack": [], "windows": 1}
    runs = {"1": {"a": h("alive"), "b": h("crash", "k")}, "2": {"a": h("crash", "k"), "b": h("alive")}, "3": {"a": h("alive"), "b": h("alive")}}; chips = dict.fromkeys(runs, "x86_64")
    r = restless(runs, chips); good.append(list(r.get("x86_64", {})) == ["a"]); print("ok   " if good[-1] else "WRONG", "only the app that changes twice is restless")
    good.append("can't tell" in verdict(h("crash", "k"), []) and verdict(h("crash", "k"), [h("crash", "k")]).startswith("ends badly")); print("ok   " if good[-1] else "WRONG", "a missing pair is never good")
    names = {"$s7SwiftUI4TextV8ResolvedV6append33_6E32F669D17DFA1C5E6B0A27238A1692LL_4with": "SwiftUI.Text.Resolved.append", "_ZL28demangling_terminate_handlerv": "demangling_terminate_handler", "_ZNK11clipboard_t7entry_t7contentEv": "clipboard_t::entry_t::content", "-[NSView frame]": "-[NSView frame]"}
    good.append(all(plain(a) == b for a, b in names.items())); print("ok   " if good[-1] else "WRONG", "names", {a: plain(a) for a, b in names.items() if plain(a) != b} or "")
    return 0 if all(good) else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="*"); p.add_argument("--json"); p.add_argument("--compare", nargs=2, metavar=("OLD", "NEW")); p.add_argument("--reference", action="append"); p.add_argument("--app"); p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest: return selftest()
    if not a.runs and not a.compare: a.runs = [str(q) for q in [*sorted((FARM / "results").glob("c84a-*.tar.xz")), FARM / "results/arm-1.tar.xz"]]
    mac = genuine(a.reference or [q for q in sorted((FARM / "reference").glob("*.tar.xz"))])
    runs, chips = {}, {}
    where = {name_of(q): q for q in [*a.runs, *(a.compare or [])]}
    if len(where) < len({str(Path(q)) for q in [*a.runs, *(a.compare or [])]}): p.error("two runs have the same name")
    for tag, path in where.items():
        found = load(path) or p.error(f"no results in {path}"); runs[tag] = {t: look(r) for t, r in found.items()}
        chips[tag] = "arm64" if any(re.search(r"registers from x0|\bTHREAD \[", (r.get("log") or "") + (r.get("callers") or "")) for r in found.values()) or tag.startswith("arm") else "x86_64"
    if a.app:
        for tag, h in [*((t, r[a.app]) for t, r in runs.items() if a.app in r), *((t["run"] + " (macOS)", t) for t in mac.get(a.app, []))]: print(tag, json.dumps(h, indent=1, ensure_ascii=False))
        return 0
    if a.compare:
        old, new = map(name_of, a.compare); data = compare(old, new, runs[old], runs[new], mac, runs, chips)
    else: data = report(runs, mac, chips)
    if a.json: Path(a.json).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    return 1 if a.compare and data["worse"] else 0


if __name__ == "__main__": sys.exit(main())

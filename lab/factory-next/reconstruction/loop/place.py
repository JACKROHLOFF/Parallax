#!/usr/bin/env python3
"""place.py: where in Darling's source does the cause of a failure lie? From one run, by rules that hold for every app; the files, the likeliest first, each with the reason.

    place.py LOG.json     a run of the farm

What it knows, and what stays when every repair is thrown away (exam.py measures how much it is worth):
  - an exception or a crash passes through a dozen functions that only carry it: those say nothing. The first function of the system behind them does
  - "unrecognized selector" is about the class that was asked, not about whoever raised it
  - whoever says a sentence can be found by the sentence; sentences that every dying program says are no news
  - what isn't compiled into this Darling can't be the cause"""
import json, os, pickle, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1] / "intelligence")]; sys.dont_write_bytecode = True
import whence

LAB = Path(os.environ.get("LAB", "/srv/lab")); TREE = LAB / "src/darling-work"
CARRIES = re.compile(r"^(linux_syscall|_darling_bsd_syscall|dserver_rpc_\w+|sys_\w+|abort(_message)?|raise|pthread_kill|__(pthread_)?kill|__abort\w*|_ZL28demangling_terminate_handlerv|_ZL15_objc_terminatev|_ZSt11__terminatePFvvE|_ZSt9terminatev|_ZN10__cxxabiv1.*|__cxa_(re)?throw|objc_exception_(re)?throw|[-+]\[NSException .*|[-+]\[NSAssertionHandler .*"
                     r"|[-+]\[NSObject(\(NSObject\))? doesNotRecognizeSelector:\]|___forwarding___|_CF_forwarding_prep_\d|_CFThrow\w*|call_load_methods|load_images|start(_wqthread)?|main|_dispatch_\w+|_pthread_\w+|__CFRunLoop\w+|__CFRUNLOOP_\w+|CFRunLoopRun\w*|_HI?ReceiveNextEvent\w*|swift_unexpectedError|swift_runtime_\w+|\$ss1?\d?_?\d*_?assertionFailure.*|\$ss17_assertionFailure.*|_ZN5swift10fatalError.*|_ZN5swift11fatalError.*|handler_linux_to_bsd|sigexc_\w+|run_app_handler\w*|fault|\?|_objc_msgForward\w*|objc_msgSend\w*|_NSEventQueueNextEvent|-\[NSApplication (run|nextEventMatchingMask:untilDate:inMode:dequeue:)\]|NSApplicationMain|UIApplicationMain)$")
EVERYBODY = re.compile(r"^(Terminating app due to|terminating due to|\*\*\* |dyld: |Darling (doesn't have|lacks)|warning, |%@ ?%@|-\[%)")
FRAME = re.compile(r"^\s*(?:at |top of the stack )?(\S+)\s{1,2}(.+?)\+0x[0-9a-f]+$"); TRACE = re.compile(r'^\s*"?\d+\s+(\S+(?: \S+)?)\s+0x[0-9a-f]+\s+(.+?) \+ \d+"?,?$')


def ways(log):
    """The stacks of a run, the last one first: [(library, function)], innermost first"""
    out, lines = [], log.split("\n"); n = 0
    while n < len(lines):
        l = lines[n]
        if l.startswith("WITNESS fault signal"): out.append([m.groups() for x in lines[n + 1:n + 48] if "registers" not in x and (m := FRAME.match(x))])
        elif l.startswith("WITNESS thrown by "): out.append([tuple(re.sub(r"\+0x[0-9a-f]+$", "", w).strip().split("  ", 1)) for w in l.removeprefix("WITNESS thrown by ").split(" < ") if "  " in w])
        elif TRACE.match(l):
            some = []
            while n < len(lines) and (m := TRACE.match(lines[n])): some.append(m.groups()); n += 1
            out.append(some); continue
        n += 1
    return [w for w in reversed(out) if w]


def telling(way, own=()):
    """The functions of a stack that aren't only carrying what happened, and aren't the program's own"""
    return [(l.strip(), re.sub(r"\((\w+)\) ", " ", f.strip())) for l, f in way if not CARRIES.match(f.strip()) and l.strip() not in own]


def of(version):
    """Answers are about the source of this version from now on (trial.py begin and forget index it), or of the nearest one below it. A Darling from before a repair must not name what the repair brought"""
    trials = LAB / "loop/trials"; at = version
    while at and not (trials / at / "whence.pickle").exists():
        try: at = json.loads((trials / at / "version.json").read_text())["base"]
        except OSError: at = None
    file = trials / at / "whence.pickle" if at else LAB / "whence.pickle"
    if whence.FILE != file:
        whence.FILE = file
        for f, k in ((compiled, "kept"), (source, "kept"), (of_class, "kept")):
            if hasattr(f, k): delattr(f, k)


def compiled():
    """The files that this Darling is made of"""
    if (c := getattr(compiled, "kept", None)) is None:
        kept, ninja = LAB / "loop/compiled-2.pickle", LAB / "devbuild/build.ninja"
        if not kept.exists() or ninja.exists() and kept.stat().st_mtime < ninja.stat().st_mtime:
            some = {m for m in re.findall(rb"/src/darling-work/(src/[^\s:|$]+\.(?:cpp|cc|mm|swift|defs|c|m|S))(?![\w.])", ninja.read_bytes())}; kept.parent.mkdir(exist_ok=True); kept.write_bytes(pickle.dumps({x.decode() for x in some}))
        c = compiled.kept = pickle.loads(kept.read_bytes()) & lies()
    return c


def lies():
    """Every file that the index of this version has something of"""
    return {f for at in source().holds.values() for f, _ in at} | {x[2] for x in source().says}


def source():
    if not hasattr(source, "kept"): source.kept = whence.Source()
    return source.kept


def plain_names(names):
    """C++ and Swift names as people write them: Class::method, or the types that stand in a Swift name"""
    names = [n for n in names if n.startswith(("_Z", "$s", "_$s"))]
    if not names: return {}
    cpp = [n for n in names if n.startswith("_Z")]; out = {}
    if cpp:
        for n, d in zip(cpp, subprocess.run(["c++filt", *cpp], capture_output=True, text=True).stdout.split("\n")):
            head = re.sub(r"<[^<>]*(?:<[^<>]*>[^<>]*)*>", "", d).split("(")[0].split(" ")[-1]; out[n] = ["::".join(head.split("::")[-2:])] if "::" in head else [head]
    for n in names:
        if "$s" in n: out[n] = [f"type {t}" for t in dict.fromkeys(m[1][:int(m[0])] for m in re.findall(r"(\d+)([A-Z]\w*)", n) if len(m[1]) >= int(m[0]) > 3)][1:4]  # the first word is the module
    return out


def where(name, more=()):
    """The compiled files that hold a method, a function or a type"""
    c = compiled(); s = source(); return [(f, n) for k in (name, *more) for f, n in s.at(k) if f in c or f.endswith(".h")]


def of_class(cls):
    """The file that a class is written in: where most of its methods are"""
    if not hasattr(of_class, "kept"):
        import collections
        of_class.kept = collections.defaultdict(collections.Counter)
        for k, at in source().holds.items():
            if k[:2] in ("-[", "+["):
                for f, n in at: of_class.kept[k[2:].split(" ")[0]][f] += 1
    c = compiled(); return [(f, 1) for f, _ in of_class.kept.get(cls, {}).most_common() if f in c][:2]


def places(d, new=(), most=6):
    """[(score, file, line, reason)], the likeliest first. NEW: the lines that no working app says"""
    log = d.get("log") or ""; found = {}
    def add(score, at, why):
        for f, n in at[:2]:
            if f not in found or found[f][0] < score: found[f] = (score, n, why)
    own = {Path(d.get("app") or "").stem}
    last = [m for m in re.findall(r"([-+])\[([\w.]+)(?:\([^)]*\))? ([\w:]+)\]: unrecognized selector", log)]
    if last: sign, cls, sel = last[-1]; add(6, of_class(cls), f"{sign}[{cls} {sel}] was asked for and isn't there"); add(4, [x for k in (f"-[{cls} {sel}]", f"+[{cls} {sel}]") for x in where(k)], f"{sel} is written here, for the other kind")
    for missing in re.findall(r"Darling doesn't have this (?:method|function) yet: [-+]\[(\w+) ", log)[-1:]: add(6, of_class(missing), f"{missing} lacks a method that was called")
    for w, way in enumerate(ways(log)[:3]):
        some = telling(way, own); plain = plain_names([f for _, f in some[:10]])
        for n, (lib, f) in enumerate(some[:10]): add(5 - 0.5 * n - 1.5 * w, where(f, plain.get(f, ())), f"{f} ({lib}) is on the way there" + (", the first that doesn't only carry it" if n == 0 else ""))
    for n, l in enumerate(list(new)[:40]):
        for words, f, at in source().say(l, 1):
            if f in compiled() and not EVERYBODY.match(words) and len(words) >= 12 and " " in words.strip(): add(3.2 if len(words) >= 24 else 1.5, [(f, at)], f'says "{words[:80]}"')
    return sorted(((s, f, n, w) for f, (s, n, w) in found.items()), key=lambda x: -x[0])[:most]


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    for s, f, n, w in places(json.loads(Path(sys.argv[1]).read_text())): print(f"{s:4.1f} {f}:{n}  {w}")

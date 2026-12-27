#!/usr/bin/env python3
"""What stands behind "N of Darling's tests pass"? Counts it again from the committed files and writes findings/tests.json.

  findings_tests.py                 measures everything and writes the findings
  findings_tests.py table TSV...    a result table of alltests.py, honestly: which `ok` only said SKIP, passed on the other kind of screen, or said no verdict at all
  findings_tests.py compare OLD NEW what a new table lost, for both forms of table (alltests.py's five columns, cycle.py's four): lost, gone, and passes that turned into skips. Ends with 1 if there is any
  findings_tests.py precision       how often lint_tests.py agrees with a reader (HAND_CHECKED below)"""
import collections, importlib.util, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import common, lint_tests

DEV = common.DEV; COMMITTED = DEV / "compat/results-x86_64.tsv"; EVIDENCE = DEV / "mac-suite/evidence"; OLDER = DEV / "unfinished/swiftui-with-authors/evidence"
P95 = EVIDENCE / "all-95patches-cloud-x86_64.tsv"
HANDOFF = DEV.parent / "DARLING_HANDOFF.md"


def read(path):
    """{test: (status, what it said)}, without the processor at the end of its name; both forms of table"""
    out = {}
    for line in Path(path).read_text().splitlines():
        c = line.split("\t")
        if len(c) > 1 and c[1] in ("ok", "FAIL", "SKIP", "NONE"): out[re.sub(r"-(?:x86_64|arm64)$", "", c[0])] = (c[1], c[4] if len(c) > 4 else "")
    return out


def honest(status, said):
    """What an `ok` stands for, by the last line that alltests.py keeps of it"""
    if status != "ok": return status
    if re.search(r"(?:^|\] )SKIP\b", said): return "ok, but skipped"
    if said.startswith("second try"): return "ok on the other screen"
    if re.fullmatch(r"DONE|READY|RESIZED|moved|changed", said.strip()): return "ok, a word for a script"
    return "ok"


def table(paths):
    for p in paths:
        rows = read(p); count = collections.Counter(honest(*r) for r in rows.values()); heard = sum(bool(s) for k, s in rows.values() if k == "ok")
        print(f"{p}: {len(rows)} rows;", ", ".join(f"{n} {k}" for k, n in count.most_common()), "" if heard else "(this table doesn't keep what a passing test said: skips can't be seen)")
        for name, r in rows.items():
            if honest(*r).startswith("ok"[:2]) and honest(*r) != "ok": print(f"  {honest(*r):24} {name}: {r[1][:90]}")


def compare(old, new):
    a, b = read(old), read(new); good = lambda r: honest(*r) == "ok"
    found = {"lost": sorted(n for n in a if a[n][0] == "ok" and n in b and b[n][0] != "ok"), "gone": sorted(a.keys() - b.keys()), "now skipped": sorted(n for n in a if good(a[n]) and n in b and honest(*b[n]).startswith("ok, but"))}
    for k, names in found.items(): print(f"{k}: {len(names)}", *names[:40])
    return found


# --- the tools themselves, with results made up here
def alltests(folder):
    """mac-suite/tools/alltests.py, in an empty lab"""
    (folder / "suite").mkdir(); (folder / "suite/alltests-skip.txt").write_text(""); (folder / "scratch").mkdir()
    keep = dict(os.environ); os.environ |= {"LAB": str(folder), "S": str(folder / "scratch"), "SCREEN_SCALE": "2"}; os.environ.pop("ONCE", None)
    try:
        spec = importlib.util.spec_from_file_location("alltests", DEV / "mac-suite/tools/alltests.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    finally: os.environ.clear(); os.environ.update(keep)


def made_up():
    """What alltests.py makes of: a test that fails on a Retina screen and passes on another; a skip; a test that says 77; a test that is gone from the second run"""
    with tempfile.TemporaryDirectory() as d:
        t = alltests(Path(d)); place = Path(d) / "x86_64"; P = lambda *n: [place / f"cocotron--{x}" for x in n]
        first = {"retina": ["FAIL", "1", "0.1", "FAIL half the pixels"], "steady": ["ok", "0", "0.1", "PASS"], "no-gl": ["ok", "0", "0.1", "SKIP: no OpenGL here"], "gone": ["ok", "0", "0.1", "PASS"]}
        def rounds(tag, programs, screen, *a, **k):
            return {f"{p.name}-x86_64": list(["ok", "0", "0.1", "PASS"] if screen == "1" else good.get(p.name.split("--")[1]) or first[p.name.split("--")[1]]) for p in programs}
        t.rounds = rounds; out = sys.stdout; sys.stdout = open(os.devnull, "w")
        try:
            good = {"retina": ["ok", "0", "0.1", "PASS"]}; t.run("before", P("retina", "steady", "no-gl", "gone"))
            good = {}; t.run("after", P("retina", "steady", "no-gl"))  # it got worse on Retina, and "gone" doesn't build any more
        finally: sys.stdout.close(); sys.stdout = out
        after = t.read("after")
        return {"fails on Retina, passes at scale 1": after["cocotron--retina-x86_64"][0], "only said SKIP": after["cocotron--no-gl-x86_64"][0], "differences that `compare` reports": len(t.differences("before", "after"))}


def refuses():
    """Does regressions.py read the table that DARLING_HANDOFF.md names as its baseline?"""
    r = subprocess.run([sys.executable, "-B", DEV / "compat/regressions.py", "x86_64", COMMITTED, COMMITTED], capture_output=True, text=True, cwd=DEV / "compat"); return r.returncode, (r.stderr.strip().splitlines() or [""])[-1].replace(str(DEV) + "/", "")


# What a reader made of 72 checks, drawn by chance from each kind (random.seed(77)) before the reader looked, and of 26 whole tests read from beginning to end. Where the reader disagreed with the tool the reader's word stands here.
HAND_CHECKED = {
    "vacuous": "semaphore-inside-process:78 webkit_page_works:112 appkit-grid-view-settling:192 placeholder-completion-handler:71",
    "roundtrip": "main-stack-whole:27 appkit-accessibility-protocol-complete:59 appkit-accessibility-protocol-complete:49 appkit-accessibility-protocol-complete:51 appkit-level-indicator-fill-colors:37 appkit-save-panel-options:108 appkit-control-factories:99 "
                 "appkit-cell-control-view:29 appkit-cell-control-view:26 nsopenglcontext-format-and-view:50 appkit-view-shadow-layer:80 appkit-binding-program-value:68 appkit-cell-answers:43 appkit-grid-view:127 appkit-grid-view:134 appkit-control-factories:77",
    "presence": "file_permissions_apply:30 coremedia_media_buffers:97 coremedia_media_buffers:88 vision_reads_text_and_codes:130 nw-listener:255 appkit-workspace-running-applications:110 videotoolbox_encoder_properties_as_session:34 appkit-grid-view-layout:783 "
                "appkit-window-order-front-draws-later:54 appkit-names-for-applications:45 framework-bundle-identifiers:24 coregraphics-type-ids:54 fork-while-busy:74 appkit-ciimage-drawing:64 coretext-default-font:25 framework-bundle-identifiers:22 "
                "printcore_printer:44 coregraphics-cgs-for-applications:48 nsurlrequest-attribution:64 coregraphics-display-transaction:31",
    "value": "quartzcore-mask-flipped:85 appkit-document-close-clears-controllers:43 dateformatter-keeps-settings:24 appkit-view-controller-presentation:73 appkit-view-alpha-without-layer:95 hiservices_accessibility_elements:53 nsstring-against-a-model:186 "
             "simd_vector_math:45 printcore_printer:52 foundation-answers-of-macos:66 appkit-grid-view-layout:476 nsdatadetector-dates:51 quartzcore-layer-render-in-context:178 nsarray-against-a-model:247 nsstring-against-a-model:56 coredata-model-features:181 "
             "appkit-level-indicator-fill-colors:35 appkit-image-alert-icons:80 swiftui_gui_control_matrix:345 swiftui_gui_lazy_children:54 appkit-view-alpha-without-layer:87 wanted:77 quartzcore-animation-values:145 appkit-document-controller-from-archive:18 "
             "quartzcore-renderer-filters:128 swiftui_gui_control_matrix:286 appkit-view-rotation:109 appkit-control-factories:54 appkit-text-attachment-bounds:82 nw-listener:286 swiftui_animation_engine:45 appkit-bezier-path-answers:90"}
READ_WHOLE = {
    "vacuous": "go-on-without-guest", "presence": "appkit-window-resize-snapshot",
    "value": "appkit-standard-menu-items main-stack-whole appkit-system-colors-macos27 serialization-round-trips appkit-window-size-in-flight predicate-formats predicate-text-matching gemm wanted appkit-font-manager-weights appkit-text-key-bindings appkit-alert-defaults "
             "appkit-window-first-shadow appkit-about-panel-options fork-while-busy coregraphics-affine-components coregraphics-transfer-tables appkit-swiftui-hosting-hooks appkit-names-for-applications json-numbers appkit-window-subclass-platform-window appkit-gradient-radial "
             "kqueue_many_short_waits file_permissions_apply"}


def precision(tests):
    """(checks that agree, checks read, tests that agree, tests read, [what differs])"""
    checks, kinds = {}, collections.defaultdict(set)
    for t in tests:
        kinds[t.name].add(t.kind)
        for at, k in t.checks: checks.setdefault(f"{t.name}:{t.text.count(chr(10), 0, at) + 1}", set()).add(k)
    read_, differ = 0, []
    for kind, names in HAND_CHECKED.items():
        for n in names.split():
            read_ += 1
            if kind not in checks.get(n, ()): differ.append(f"{n} is {kind}, not {'/'.join(checks.get(n, ['found']))}")
    whole = [(n, k) for k, names in READ_WHOLE.items() for n in names.split()]; right = sum(k in kinds[n] for n, k in whole)
    return read_ - len(differ), read_, right, len(whole), differ


def git(*words): return subprocess.run(["git", "-C", DEV, *map(str, words)], capture_output=True, text=True).stdout


def measure():
    tests, changed = lint_tests.collect(lint_tests.default_paths()); rows = [t.row() for t in tests]; right, seen, whole, all_whole, differ = precision(tests)
    now, p95 = read(COMMITTED), read(P95); raw = [l.split("\t") for l in COMMITTED.read_text().splitlines()]; count = collections.Counter(r[0] for r in now.values())
    skipped = [n for n, r in p95.items() if honest(*r) == "ok, but skipped"]; words = [n for n, r in p95.items() if honest(*r) == "ok, a word for a script"]
    tables = [p for p in [COMMITTED, *EVIDENCE.rglob("*.tsv"), *OLDER.glob("all-*.tsv")] if read(p)]
    code, why = refuses(); tool = made_up(); lost = sorted(n for n in p95 if p95[n][0] == "ok" and now.get(n, ("gone",))[0] != "ok")
    needs_wayland = [n for n in skipped if "DARLING_APPKIT_BACKEND" in p95[n][1]]; sets = [f for f in git("grep", "-l", "DARLING_APPKIT_BACKEND", "--", "*.py", "*.sh").split() if "discovery-audit" not in f]
    m = re.search(r"run `a5`: \*\*([\d,]+) pass, ([\d,]+) fail\*\*, (\d+) need something beside them, (\d+) don't build", HANDOFF.read_text()); a5 = [int(x.replace(",", "")) for x in m.groups()] if m else [0] * 4
    left_out = [l for l in (DEV / "mac-suite/suite/alltests-skip.txt").read_text().splitlines() if "--" in l]
    kinds = collections.Counter(r["kind"] for r in rows); flags = collections.Counter(f for r in rows for f in r["flags"]); early = [r for r in rows if "early-ok" in r["flags"]]
    checks = collections.Counter(); [checks.update(r["checks"]) for r in rows]
    wayland = [n for n in p95 if "wayland" in n and p95[n][0] == "ok"]
    return locals()


def findings():
    v = measure(); F = []; run = "python3 -B findings_tests.py"
    def add(id, title, status, measures, misleads, numbers, repair, reproduce=run, **more): F.append(dict(id=id, area="guest tests", title=title, status=status, measures=measures, misleads=misleads, numbers=numbers, reproduce=reproduce, repair=repair, **more))
    count, a5, left = v["count"], v["a5"], len(v["left_out"])
    add("tests-baseline-unreadable", "The command that has to notice a lost test can't read the baseline that is committed for it", "measured", "compat/regressions.py with compat/results-x86_64.tsv (DARLING_HANDOFF.md names the two together)", "blind to",
        {"exit code": v["code"], "says": v["why"], "rows that it refuses": len(v["now"]), "passed on 23 December (all-95patches) and don't in the committed table": len(v["lost"]), "which": v["lost"]},
        "Let triage.read() take cycle.py's four columns too (test, status, date, build) and names without a processor; or use `findings_tests.py compare OLD NEW`, which reads both.",
        "python3 -B ../compat/regressions.py x86_64 ../compat/results-x86_64.tsv ../compat/results-x86_64.tsv; python3 -B findings_tests.py compare ../mac-suite/evidence/all-95patches-cloud-x86_64.tsv ../compat/results-x86_64.tsv",
        files=["compat/triage.py:22", "compat/regressions.py:42", "mac-suite/tools/cycle.py:142"])
    add("tests-skip-counts-as-pass", "Tests that only said SKIP are counted as passed", "measured", "`ok` in every alltests.py table and the headline sums", "too good",
        {"passes in all-95patches-cloud-x86_64.tsv": sum(r[0] == "ok" for r in v["p95"].values()), "of these only SKIP": len(v["skipped"]), "all of these `ok` in the committed table": all(v["now"].get(n, ("",))[0] == "ok" for n in v["skipped"]),
         "tests with an early way out with 0 among those readable here": v["flags"]["early-ok"], "tests that end with 77 instead, which counts as a failure": v["flags"]["skip-is-fail"]},
        "In mactest_run.py: code 77, or 0 with a last line that begins with SKIP, is SKIP (not `ok  `, not FAIL). Count SKIP beside the passes. Then let new tests end with 77.", "python3 -B findings_tests.py table ../mac-suite/evidence/all-95patches-cloud-x86_64.tsv",
        files=["mac-suite/suite/mactest_run.py:61", "mac-suite/tools/alltests.py:88"], reach={"functions": len(v["skipped"])})
    add("tests-wayland-never-ran", "Most Wayland tests that pass never ran: they want a variable that nothing here sets", "measured", "the tests of Darling's Wayland window system, the one our Linux desktop uses", "too good",
        {"tests with `wayland` in their name that passed": len(v["wayland"]), "of these only SKIP": len([n for n in v["wayland"] if n in v["skipped"]]), "skips that ask for DARLING_APPKIT_BACKEND=wayland": len(v["needs_wayland"]), "scripts here that set it": len(v["sets"]), "which": v["needs_wayland"]},
        "Give `DARLING_APPKIT_BACKEND=wayland` to the tests in mactest_run.py (beside PIXEL_GRAB in `eyes`; cloud/as-lab.sh drops it from the environment) unless SCREEN=x11, and run the listed tests. They cover fullscreen, window state, scale, stale configures, pointer lock.",
        files=["mac-suite/suite/mactest_run.py:56", "cloud/as-lab.sh:9"])
    add("tests-wayland-would-run", "With that variable these tests do run and some fail", "hypothesis", "as above", "blind to", {}, "As above.", settle="In a lab: put DARLING_APPKIT_BACKEND=wayland into `eyes` and run t.sh with the names in tests-wayland-never-ran; some may also want a script beside them.")
    add("tests-second-screen", "A test that begins to fail on a Retina screen stays `ok`, and `compare` reports nothing", "measured", "alltests.py run and compare, factory/regress.sh, cycle.py", "too good",
        v["tool"] | {"tables here that keep the word `second try`": sum("second try" in p.read_text() for p in v["tables"]), "tables looked at": len(v["tables"])},
        "Write the status as `ok@1` or a column of its own, let compare() and cycle.py treat ok -> ok@1 as a loss, and print the names. docs/DARLING-NOTES.md:325 says 23 of 27 tests that looked lost pass only at scale 1; no committed table says which.",
        files=["mac-suite/tools/alltests.py:84", "mac-suite/tools/alltests.py:92", "docs/DARLING-NOTES.md:325"])
    add("tests-gone-unseen", "Tests that no longer build leave the table, and `compare` doesn't say so (nor cycle.py, by reading its code)", "measured", "alltests.py compare (used by factory/regress.sh for `nothing is lost`), scratch/cycle/results.tsv", "too good",
        {"differences reported when one test fell out and one began to fail on Retina": v["tool"]["differences that `compare` reports"], "NONE or not-built rows in all tables here": sum(k == "NONE" for p in v["tables"] for k, _ in read(p).values()), "don't build in run a5 (handoff)": a5[3], "left out by alltests-skip.txt without being counted": left},
        "Write a row NOT-BUILT for each source that doesn't build and LEFT-OUT for each name in alltests-skip.txt; let compare() print names that are in A alone. cycle.py: a picked test without a row in all-cycle.tsv must not keep its old `ok`.",
        files=["mac-suite/tools/alltests.py:92", "mac-suite/tools/alltests.py:99", "mac-suite/tools/cycle.py:141", "factory/regress.sh:17"])
    passed, failed, beside, unbuilt = a5
    add("tests-headline-share", "The headline leaves out what doesn't build, needs a script or never ends", "measured", "DARLING_HANDOFF.md: 3,479 pass, 235 fail", "too good",
        {"pass of pass+fail, %": round(100 * passed / max(1, passed + failed), 1), "pass of all test sources (with 64 beside, 300 not built, 51 left out), %": round(100 * passed / max(1, sum(a5) + left), 1), "all sources": sum(a5) + left},
        "Say both: share of what ran, and share of all sources.", files=["DARLING_HANDOFF.md:68"])
    add("tests-table-is-older", "The committed table isn't the run that the handoff describes, and is put together from four runs", "measured", "compat/results-x86_64.tsv, called `the last whole test run` in DARLING_HANDOFF.md:132", "too bad",
        {"committed": dict(count), "handoff, run a5": dict(zip(("pass", "fail", "need something", "don't build"), a5)), "runs in the table": dict(collections.Counter(r[3] for r in v["raw"])), "days and hours": sorted({r[2][:13] for r in v["raw"]}), "tables here for a5 or for the 2,534 tests of commit 5413fcdb": sum(abs(len(read(p)) - n) < 20 for p in v["tables"] for n in (sum(a5[:3]), 2534))},
        "Commit scratch/all-TAG.tsv (packed: 5 columns) with every sum that is written down; make the table from it with one command, with the build's identity in it.", files=["DARLING_HANDOFF.md:68", "DARLING_HANDOFF.md:132"])
    add("tests-word-for-a-script", "Passing tests whose last word is DONE, READY, RESIZED or moved probably wait for a script to judge them", "hypothesis", "`ok` of these tests", "too good", {"tests": len(v["words"]), "which": v["words"]},
        "Read their sources; give each a judgement or a line `needs ...` in alltests-args.txt.", "python3 -B findings_tests.py table ../mac-suite/evidence/all-95patches-cloud-x86_64.tsv",
        settle="Their sources are in Darling's repositories, not here. In a lab: lint_tests.py $LAB/src/darling-work/src/external/*/tests $LAB/src/darling-work/tests/src --list vacuous")
    kinds = v["kinds"]
    add("tests-own-are-strong", "Our own new tests do compare: the suspicion that they prove little is wrong", "measured", "test sources that the patches in this repository add", "blind to",
        {"read": len(v["rows"]), "different names": len({r["name"] for r in v["rows"]}), **{k: kinds[k] for k in lint_tests.ORDER}, "single checks": dict(v["checks"]), "only changed by a patch, so not readable here": v["changed"], "rows in the committed table": len(v["now"]), "linter agrees with a reader": f"{v['right']} of {v['seen']} checks, {v['whole']} of {v['all_whole']} tests", "where it doesn't": v["differ"]},
        f"Run lint_tests.py over the lab's whole source: more than {(len(v['now']) - len(v['rows'])) // 100 * 100} of the tests that make up the sums are Darling's own and nobody here has looked at them. Keep it as a gate: lint_tests.py --gate BASELINE.json.", "python3 -B lint_tests.py; python3 -B findings_tests.py precision")
    add("tests-guard-is-the-feature", "Tests that end with 0 when something is missing, and in most of them that is the very thing they test", "measured", "nsopenglcontext-format-and-view, quartzcore-metal-layer-default-size, webkit_page_with_files and others", "too good",
        {"tests": len(v["early"]), "checks that such an end leaves out": sum(sum(r["checks"].values()) for r in v["early"]), "which": sorted(r["name"] for r in v["early"])},
        "End with 77 there, and count SKIP apart (tests-skip-counts-as-pass). If OpenGL contexts, CAMetalLayer or the web engine break as a whole, these turn green.", "python3 -B lint_tests.py --list early-ok",
        files=["unfinished/rebase-c84a55145e/patches/context-and-view.patch", "unfinished/rebase-c84a55145e/patches/layer-scale.patch", "unfinished/rebase-c84a55145e/patches/web-pages.patch"])
    common.write_findings("tests", F); return F


def main(argv):
    if argv[:1] == ["table"]: table(argv[1:]); return 0
    if argv[:1] == ["compare"]: return int(any(compare(*argv[1:3]).values()))
    if argv[:1] == ["precision"]:
        right, seen, whole, all_whole, differ = precision(lint_tests.collect(lint_tests.default_paths())[0]); print(f"{right} of {seen} checks and {whole} of {all_whole} tests as a reader has them", *differ, sep="\n  "); return 0
    for f in findings(): print(f"{f['status']:10} {f['id']}: {f['title']}\n           {json.dumps(f['numbers'], ensure_ascii=False)[:330]}")
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))

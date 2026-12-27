"""Shared by every tool of discovery-audit: where things are, the recordings of macOS (never the blind lists), and the one form in which findings are written down.

A finding says what was measured and what is only thought. `status` is "measured" (the command under `reproduce` prints the numbers under `numbers`) or "hypothesis" (what would settle it stands under `settle`)."""
import concurrent.futures, json, lzma, os, re, sys, tarfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEV = HERE.parent
REFERENCE = DEV / "farm/reference"
# TO_THE_MAC.md: nobody looks into these lists before their number has been taken; the project names them in one file. Without that file, the ones known when this was written
BLIND = {int(n) for n in (REFERENCE / "BLIND").read_text().split("#")[0].split()} if (REFERENCE / "BLIND").exists() else {4, 8, 12, 15}


def blind(name):
    """Does this file or folder belong to a list that has to stay unread? (unseen-4.tar.xz, seam-unseen-8, unseen-12.txt)"""
    m = re.search(r"unseen-(\d+)", str(name))
    return bool(m) and int(m[1]) in BLIND


def loads(text):
    """Some recordings lost part of an escape when the home folder was taken out of them (the same repair as in farm/against.py)"""
    return json.loads(re.sub(r'\\(?:(["\\/bfnrt]|u[0-9a-fA-F]{4})|)', lambda e: e[0] if e[1] else r"\\", text))


def recordings():
    """{pack: {app: what the tester saw on macOS}}, without the blind lists"""
    out = {}
    for pack in sorted(REFERENCE.glob("*.tar.xz")):
        if blind(pack.name): continue
        with tarfile.open(pack) as t:
            out[pack.name.removesuffix(".tar.xz")] = {Path(m.name).stem: loads(t.extractfile(m).read().decode()) for m in t if m.name.endswith(".json")}
    return out


def seams():
    """[(folder, app, path)] of the border recordings, without the blind lists"""
    return [(d.name, p.name.split(".")[0], p) for d in sorted(REFERENCE.glob("seam-*")) if d.is_dir() and not blind(d.name) for p in sorted(d.glob("*.txt.xz"))]


def spread(work, jobs, start=None, given=()):
    """work(job) for each job on all processors, in their order: reading 500 recordings one after another takes minutes. START(*GIVEN) runs once in each process."""
    jobs = list(jobs)
    if len(jobs) < 8: 
        if start: start(*given)
        return [work(j) for j in jobs]
    with concurrent.futures.ProcessPoolExecutor(min(4, os.cpu_count() or 1), initializer=start, initargs=given) as pool: return list(pool.map(work, jobs, chunksize=2))


def text(path):
    path = Path(path)
    return lzma.open(path, "rt", errors="replace").read() if path.suffix == ".xz" else path.read_text(errors="replace")


FIELDS = {"id", "area", "title", "status", "measures", "misleads", "numbers", "reproduce", "repair"}


def write_findings(name, findings):
    """findings/NAME.json. Each finding: id, area, title, status, measures (which existing number or tool), misleads ("too good", "too bad", "blind to"), numbers {}, reproduce (a command run from discovery-audit), repair (what to do), and
    if there is any: reach {"apps": n, "functions": n}, settle, files [path:line]"""
    for f in findings:
        if missing := FIELDS - f.keys(): raise ValueError(f"{f.get('id')}: lacks {missing}")
        if f["status"] not in ("measured", "hypothesis"): raise ValueError(f"{f['id']}: status {f['status']}")
        if f["status"] == "hypothesis" and not f.get("settle"): raise ValueError(f"{f['id']}: a hypothesis needs what would settle it")
    done = json.loads((HERE / "repairs/done.json").read_text())  # what was repaired since the audit: the title keeps what was found, the numbers say how it is now
    for f in findings:
        if f["id"] in done: f["repaired"] = done[f["id"]]
    to = HERE / "findings" / f"{name}.json"
    to.write_text(json.dumps({"tool": name, "findings": findings}, indent=1, ensure_ascii=False) + "\n")
    print(to.relative_to(DEV), len(findings), "findings")

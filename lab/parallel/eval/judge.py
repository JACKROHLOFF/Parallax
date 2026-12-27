#!/usr/bin/env python3
"""judge.py OUT.tsv PATCH...: puts patches through the gate one by one (--complete, each by itself on the base; A.patch+B.patch: B, laid behind A that it stands on; what a reader decided where the gate says "read" stands in readings.tsv; -- --reverse for those that are in the base already) and writes one line each: a table that everybody can read and check. JOBS=2 at once. Further words for the gate behind "--"."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; a = sys.argv[1:]; more = []
if "--" in a: k = a.index("--"); a, more = a[:k], a[k + 1:]
out, patches = Path(a[0]), a[1:]
HEAD = "patch\tverdict\tevidence\twon work\twon proof\tlost work\tlost proof\tsessions won\tsessions lost\ttests won\ttests lost\tflags\treason\tbase\tseconds\n"


def one(i):
    these = patches[i].split("+"); name = "/".join(Path(these[-1]).parts[-2:]) + (" (behind " + ", ".join(re.match(r"[0-9]*", Path(p).name)[0] or Path(p).stem for p in these[:-1]) + ")" if these[1:] else ""); v = json.loads(subprocess.run([HERE / "gate", *([] if "--full" in more else ["--complete"]), *more, *these], capture_output=True, text=True).stdout or '{"verdict": "error", "reasons": ["no answer"]}')
    t = v.get("total", {}); tests = v.get("tests", {}); lost = [f"{Path(n).name} ({x})" for x, r in tests.items() for n in r["lost"]]; why = "; ".join([*v["reasons"], *(["not asked: " + ", ".join(v["not_asked"])] if v.get("not_asked") else []), *(["lost: " + ", ".join(v.get("work_lost", [])[:3])] if v.get("work_lost") else []), *(["tests: " + ", ".join(lost[:5])] if lost else []), *([v["compiled"]["failed"][0][:160]] if v.get("compiled", {}).get("failed") else [])])
    (out.parent / "verdicts").mkdir(exist_ok=True); (out.parent / "verdicts" / (re.sub(r"[/ (),]+", "-", name).strip("-") + ".json")).write_text(json.dumps(v, indent=1) + "\n")
    row = [name, v["verdict"], v.get("evidence", ""), t.get("won", 0) - t.get("proof_won", 0), t.get("proof_won", 0), t.get("lost", 0) - t.get("proof_lost", 0), t.get("proof_lost", 0), t.get("sessions_won", 0), t.get("sessions_lost", 0), sum(len(r["won"]) for r in tests.values()), len(lost), len(v.get("flags") or []), why.replace("\t", " ").replace("\n", " ")[:600], v.get("base", ""), v.get("seconds", "")]
    print("\t".join(map(str, row)), flush=True); return row


with ThreadPoolExecutor(int(os.environ.get("JOBS", 2))) as pool: rows = list(pool.map(one, range(len(patches))))
old = {l.split("\t")[0]: l for l in out.read_text().splitlines(True)[1:]} if out.exists() else {}
old.update({r[0]: "\t".join(map(str, r)) + "\n" for r in rows}); out.write_text(HEAD + "".join(old[k] for k in sorted(old)))

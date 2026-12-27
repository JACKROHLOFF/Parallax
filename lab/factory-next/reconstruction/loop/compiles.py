#!/usr/bin/env python3
"""compiles.py COPY: does what is changed in a copy of the source (LAB/loop/copy) compile? The build's own commands, with the copy's file in place of the source's; nothing is installed and the build folder is not written to.
Seconds instead of a build, and also while another build runs. C, C++, Objective-C and assembler; Swift modules are compiled whole and are left out"""
import os, re, shlex, subprocess, sys
from pathlib import Path
LAB = Path(os.environ.get("LAB", "/srv/lab")); BUILD, WORK = LAB / "devbuild", LAB / "src/darling-work"; copy = Path(sys.argv[1] if len(sys.argv) > 1 else LAB / "loop/copy").resolve()
git = lambda *a: subprocess.run(["git", *a], cwd=copy, capture_output=True, text=True, check=True).stdout.split("\n")
files = [f for f in dict.fromkeys(git("diff", "--name-only", "HEAD") + git("ls-files", "-o", "--exclude-standard")) if f and "/tests/" not in f]; heads = [f for f in files if f.endswith((".h", ".hpp"))]
known = subprocess.run(["ninja", "-C", str(BUILD), "-t", "compdb"], capture_output=True, text=True).stdout; import json; known = json.loads(known) if known.strip().startswith("[") else []; bad = 0
for f in files:
    if f in heads or not re.search(r"\.(c|m|mm|cc|cpp|S|s)$", f): print(f"        {f}: " + ("a header, seen through the files that use it" if f in heads else "not looked at")); continue
    jobs = [c for c in known if c["output"].endswith((".o", ".o.tmp")) and Path(os.path.normpath(os.path.join(c["directory"], c["file"]))) in ((WORK / f), (WORK / f).resolve())]
    if not jobs: print(f"        {f}: the build doesn't know it"); continue
    for c in jobs[:2]:
        cmd = c["command"].split(" && ")[-1] if " && " in c["command"] else c["command"]; a = shlex.split(cmd.replace(" || :", "")); out = []; skip = False
        for x in a:
            if skip: skip = False; out.append("/dev/null"); continue
            if x in ("-o", "-MF"): skip = True
            out.append(x.replace(str(WORK) + "/", str(copy) + "/") if f in x or (x.startswith("-I") or x.startswith("-iquote")) and heads else x)
        p = subprocess.run([str(copy / f) if x.endswith("/" + f) else x for x in out], cwd=c["directory"], capture_output=True, text=True); own = [l for l in p.stderr.split("\n") if re.search(r"(error|warning):", l) and Path(f).name in l]; bad += p.returncode != 0
        print(f"{'ok  ' if p.returncode == 0 else 'FAIL'}    {f}" + "".join("\n            " + l[:260] for l in (own or p.stderr.split("\n")[-12:] if p.returncode else own)[:12]))
sys.exit(bad > 0)

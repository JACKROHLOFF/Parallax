#!/bin/bash
# arm.sh TREE FILE...: compiles these files of TREE for arm64 with Darling's own flags (nothing is linked or run)
export LAB=/srv/lab T=$1; shift; export F="$*"
exec unshare -m bash -c 'mount --make-rprivate /; for d in src b; do mount --bind $LAB/$d/$T $LAB/$d/comb; done; cd $LAB/b/comb; ninja=$(ls -d /nix/store/*-ninja-1*/bin/ninja | head -1); $ninja -t compdb > /tmp/cdb.json; python3 - $F <<P
import json,subprocess,sys,shlex
db=json.load(open("/tmp/cdb.json"))
for f in sys.argv[1:]:
    c=[e for e in db if e["file"].endswith(f) and "-c" in e["command"] and "dyld" not in e.get("output","")]
    if not c: print("no command",f); continue
    a=shlex.split(c[0]["command"]); 
    if "ccache" in a[0]: a=a[1:]
    a=[x.replace("x86_64-apple","arm64-apple") for x in a]; a=["arm64" if x=="x86_64" else x for x in a]; a[a.index("-o")+1]="/tmp/arm.o"
    r=subprocess.run(a,capture_output=True,text=True); print(r.returncode,f," ".join(x for x in a if "arch" in x or "arm64" in x)[:80]); print("\n".join(l for l in r.stderr.splitlines() if "error" in l)[:600])
P'

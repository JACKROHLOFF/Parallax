#!/usr/bin/env python3
"""tc.py [FILE...]: type-check the merged SwiftUI (upstream-watch/with-authors) as the build would compile it, arm64, without building.
With file names (base names) only those are checked. Errors: scratch/tc.txt, one line each."""
import os,re,shlex,subprocess,sys,glob,collections
L=os.environ.get("LAB",os.path.expanduser("~/maclab-darling-lab")); W=L+"/upstream-watch/with-authors/Sources"; D=L+"/scratch/tc"; O=L+"/src/darling-work/src/external/OpenSwiftUI/Sources"
S=L+"/scratch/swiftui-cmds.txt"
os.makedirs(D,exist_ok=True)
r=subprocess.run([L+"/tools/bin/python3",L+"/src/darling-work/src/external/swift/overlays/OpenSwiftUI/stage/stage-as-swiftui.py",W,D+"/Sources"],capture_output=True,text=True)
if r.returncode: sys.exit(r.stdout+r.stderr)



# a command that is too long for one line lies in a script of its own beside the build
long=[" && ".join(x for x in open(f).read().replace("\\\n"," ").split("\n") if x.strip() and not x.startswith(("#","set "))) for f in glob.glob(L+"/devbuild/src/external/swift/CMakeFiles/*.sh")]
line=next(l for l in [*open(S),*long] if "-module-name SwiftUI " in l and "arm64-apple" in l).split("&& ",1)[1]
line=line.split(" && ")[0].strip()
a=shlex.split(line); out=[]; i=0
while i<len(a):
    x=a[i]
    if x in("-output-file-map","-emit-module-path","-module-cache-path"): i+=2; continue
    if x in("-c","-emit-module","-O") or "openswiftui-stage/Sources" in x: i+=1; continue
    out.append(x.replace(L+"/devbuild/src/external/swift/openswiftui-modulemaps/COpenSwiftUI.modulemap",W+"/COpenSwiftUI/module.modulemap").replace(L+"/devbuild/src/external/swift/openswiftui-modulemaps/SwiftUI.modulemap",D+"/SwiftUI.modulemap").replace(O,W)); i+=1
src=sorted(p for t in("OpenSwiftUICore","OpenSwiftUI") for d,_,f in os.walk(D+"/Sources/"+t) for p in(os.path.join(d,n) for n in f if n.endswith(".swift")) if not p.endswith(("Macro/PreviewMacro.swift","Integration/LegacyPreviewProvider.swift")))
comp,rest=out[0],out[1:]
open(D+"/SwiftUI.modulemap","w").write('module SwiftUI {\n header "%s/OpenSwiftUI_SPI/Public/OpenSwiftUICore.h"\n header "%s/COpenSwiftUI/Public/OpenSwiftUI.h"\n export *\n}\n'%(W,W))
if "-import-underlying-module" not in rest: rest+=["-import-underlying-module","-Xcc","-fmodule-map-file="+D+"/SwiftUI.modulemap"]
rest+=["-module-cache-path",D+"/modules"]
want=[x if x.endswith(".swift") else x+".swift" for x in sys.argv[1:]]
if want:
    r=subprocess.run([comp,"-###","-typecheck"]+[x for x in rest if x not in("-no-whole-module-optimization","-enable-batch-mode")]+["-whole-module-optimization"]+src,capture_output=True,text=True)
    front=next(l for l in r.stdout.splitlines()+r.stderr.splitlines() if "-frontend" in l)
    f=shlex.split(front); f=[x for x in f if x not in src]
    # a long command puts the files into a list
    if "-filelist" in f: k=f.index("-filelist"); del f[k:k+2]
    for k,x in enumerate(list(f)):
        if x.startswith("@"): f[k:k+1]=shlex.split(open(x[1:]).read())
    f=[x for x in f if x not in src]
    if "-filelist" in f: k=f.index("-filelist"); del f[k:k+2]
    cmd=f
    for p in src: cmd+=(["-primary-file",p] if os.path.basename(p) in want else [p])
else: cmd=[comp,"-typecheck"]+rest+src
open(D+"/args","w").write("\n".join(shlex.quote(x) for x in cmd[1:]))
r=subprocess.run(["systemd-run","--user","--scope","--quiet","-p","MemoryMax=10G","-p","MemorySwapMax=512M","nice","-n","19",cmd[0],"@"+D+"/args"],capture_output=True,text=True,cwd=L+"/devbuild/src/external/swift")
t=r.stdout+r.stderr; open(L+"/scratch/tc-full.txt","w").write(t)
seen=collections.OrderedDict()
for l in t.splitlines():
    e=re.match(r"(.*?):(\d+):(\d+): error: (.*)",l) or re.match(r"()()()(?:<unknown>:0: )?error: (.*)",l)
    if e: seen["%s:%s: %s"%(e[1].replace(D+"/Sources/","").replace(W,"W"),e[2],e[4])]=1
open(L+"/scratch/tc.txt","w").write("\n".join(seen)+"\n")
print("exit",r.returncode,"errors",len(seen)); by=collections.Counter(x.split(":")[0].split("/")[-1] for x in seen)
print("  ".join("%s %d"%x for x in by.most_common(60)))

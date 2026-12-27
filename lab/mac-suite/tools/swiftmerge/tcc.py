#!/usr/bin/env python3
"""tcc.py: check the C and Objective-C sources (and the headers as a module) of upstream-watch/with-authors as the build would compile them, arm64."""
import os,re,shlex,subprocess,sys,glob,collections,concurrent.futures as F
L=os.environ.get("LAB",os.path.expanduser("~/maclab-darling-lab")); W=L+"/upstream-watch/with-authors/Sources"; O=L+"/src/darling-work/src/external/OpenSwiftUI/Sources"; D=L+"/scratch/tc"
S=L+"/scratch/swiftui-cmds.txt"; os.makedirs(D,exist_ok=True)
def flags(group):
    line=next(l for l in open(S) if "/openswiftui-objects/%s/arm64 &&"%group in l and "/clang " in l); a=shlex.split(line.split("&& ")[2]); out=[]; i=0
    while i<len(a):
        if a[i] in("-MF","-o","-c","-x"): i+=2; continue
        if a[i] in("-MMD","-O2","-fobjc-arc"): i+=1; continue
        out.append(a[i].replace(L+"/devbuild/src/external/swift/openswiftui-modulemaps/COpenSwiftUI.modulemap",W+"/COpenSwiftUI/module.modulemap").replace(O,W)); i+=1
    return out
plain,modular=flags("SwiftUI"),flags("SwiftUIModular")
src=sorted(p for t in("COpenSwiftUI","OpenSwiftUI_SPI") for d,_,f in os.walk(W+"/"+t) for p in(os.path.join(d,n) for n in f if n.endswith((".c",".m"))) if "/UIKit/" not in p and not p.endswith("/PreviewProvider.m"))
want=[p for p in src if not sys.argv[1:] or any(x in p for x in sys.argv[1:])]
umb=D+"/umbrella.m"; open(umb,"w").write("@import COpenSwiftUI;\n@import OpenSwiftUI_SPI;\n@import QuartzCore_Private;\n@import CoreGraphics_Private;\n@import CoreText_Private;\n@import CoreFoundation_Private;\n@import libAccessibilityPrivate;\n@import UIFoundation_Private;\n@import OpenSwiftUICSymbols;\n@import ImageIO_Private;\n@import CoreUI_Private;\n@import kdebug_Private;\n@import dyldPrivate;\n")
def run(p):
    m=p==umb or bool(re.search(r"/Overlay/CoreGraphics/[^/]*\.m$|/CUIDefaultDisplayGamut\.m$",p)) or "@import" in open(p).read()
    cmd=(modular if m else plain)+["-ferror-limit=0","-fsyntax-only"]+(["-fmodules-cache-path="+D+"/cmodules"] if m else [])+(["-x","c"] if p.endswith(".c") else ["-x","objective-c","-fobjc-arc"])+[p]
    cmd=[x for i,x in enumerate(cmd) if not(x.startswith("-fmodules-cache-path=") and "/scratch/tc" not in x)]
    r=subprocess.run(["nice","-n","19"]+cmd,capture_output=True,text=True); return p,m,r.returncode,r.stderr
out=[]; bad=[]
with F.ThreadPoolExecutor(3) as ex:
    for p,m,rc,err in ex.map(run,[umb]+want):
        e=[l for l in err.splitlines() if re.search(r"(fatal )?error: ",l) and not l.startswith(" ")]
        if rc: bad.append(p); out+=["== %s%s"%(p.replace(W+"/","")," (modules)" if m else "")]+["   "+l.replace(W+"/","").replace(L+"/src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/System/Library/Frameworks/","SDK/") for l in e]
open(L+"/scratch/tcc.txt","w").write("\n".join(out)+"\n"); print(len(want),"sources,",len(bad),"with errors"); 
c=collections.Counter(l for l in out if not l.startswith("==")); print("\n".join("%3d %s"%(n,l.strip()[:230]) for l,n in c.most_common(70)))

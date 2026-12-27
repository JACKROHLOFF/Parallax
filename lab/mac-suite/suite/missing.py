"""missing.py ROOT APP...: what an app needs from macOS that this Darling lacks: libraries and symbols. Without them it doesn't open.

ROOT is $DARLING/opt/libexec/darling, APP an .app folder (unpacked). OVERLAY=devparts counts parts laid over it. ARCH=arm64 looks at the Apple Silicon half (default x86_64).
weak.py lists the optional ones. Needs llvm-objdump, llvm-otool and llvm-nm (env.sh puts them on the PATH)."""
import os,re,subprocess,sys,functools
ROOT=sys.argv[1]; ARCH=os.environ.get("ARCH","x86_64")
def run(*a): return subprocess.run([*a],capture_output=True,text=True,errors="replace").stdout
def real(p):
    # resolve inside ROOT
    for _ in range(20):
        q=ROOT; parts=p.strip("/").split("/"); changed=False
        for i,c in enumerate(parts):
            n=q+"/"+c
            if os.path.islink(n):
                t=os.readlink(n); rest="/".join(parts[i+1:])
                base=t if t.startswith("/") else os.path.normpath(q[len(ROOT):]+"/"+t)
                if t.startswith(ROOT): base=t[len(ROOT):]
                p=base+("/"+rest if rest else ""); changed=True; break
            q=n
        if not changed:
            over=os.environ.get('OVERLAY',''); laid=over+'/libexec/darling'+q[len(ROOT):]  # parts laid over the package, as MACLAB_PARTS
            return laid if over and os.path.isfile(laid) else q if os.path.isfile(q) else None
@functools.lru_cache(None)
def exports(p,depth=0):
    f=real(p)
    if not f: return None
    out=run("llvm-objdump","--macho","--arch="+ARCH,"--exports-trie",f)
    s=set(re.findall(r"^(?:0x[0-9A-Fa-f]+|\[re-export\])\s+(\S+)",out,re.M))
    hdr=run("llvm-otool","-arch",ARCH,"-l",f)
    for m in re.finditer(r"cmd LC_REEXPORT_DYLIB\n.*?name (\S+)",hdr,re.S):
        if depth<8: s|=exports(m[1],depth+1) or set()
    return frozenset(s)
def machos(app):
    for d,_,fs in os.walk(app):
        for f in fs:
            p=os.path.join(d,f)
            if os.path.islink(p): continue
            with open(p,"rb") as h: m=h.read(4)
            if m in (b"\xca\xfe\xba\xbe",b"\xcf\xfa\xed\xfe",b"\xca\xfe\xba\xbf"): yield p
for app in sys.argv[2:]:
    libs,syms={},{}
    for f in machos(app):
        h=run("llvm-otool","-arch",ARCH,"-l",f); deps={}
        for m in re.finditer(r"cmd LC_(LOAD|LOAD_WEAK|REEXPORT)_DYLIB\n.*?name (\S+)",h,re.S): deps[m[2]]=m[1]
        rel=f[len(app):].lstrip("/")
        for d,k in deps.items():
            if d.startswith(("/System","/usr")) and k!="LOAD_WEAK" and real(d) is None: libs.setdefault(d,[]).append(rel)
        short={os.path.basename(d).rsplit(".dylib",1)[0]:d for d in deps}
        for line in run("llvm-nm","-arch",ARCH,"-u","-m",f).splitlines():
            m=re.match(r"\s*\(undefined\) (weak )?external (\S+) \(from (\S+)\)",line)
            if not m or m[1]: continue
            d=short.get(m[3]) or next((v for k,v in short.items() if k.split(".")[0]==m[3].split(".")[0]),None)
            if not d or not d.startswith(("/System","/usr")) or deps[d]=="LOAD_WEAK": continue
            e=exports(d)
            if e is not None and m[2] not in e: syms.setdefault(d,{}).setdefault(m[2],set()).add(rel)
    print("==",os.path.basename(app))
    for d,u in sorted(libs.items()): print("  no library",d,"<-",", ".join(sorted(set(u)))[:120])
    for d,s in sorted(syms.items()):
        print(f"  {os.path.basename(d)}: {len(s)} missing:", " ".join(sorted(s))[:int(os.environ.get('WIDTH','700'))])

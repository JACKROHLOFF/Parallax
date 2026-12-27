"""surfaces.py FOLDER [PATTERN]: every shared picture-sized memory in the programs matching PATTERN (default Steam's helpers);
saves those of Steam's 700x440 sign-in window as pictures. Shows whether an app drew something that never reached the screen."""
import subprocess,sys,os
from collections import Counter
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for p in subprocess.run(["pgrep","-u",str(os.getuid()),"-f",sys.argv[2] if len(sys.argv)>2 else "Steam Helper"],capture_output=True,text=True).stdout.split():
    try: cmd=open(f"/proc/{p}/cmdline","rb").read().replace(b"\0",b" ").decode(errors="replace"); maps=open(f"/proc/{p}/maps").read().splitlines(); mem=open(f"/proc/{p}/mem","rb")
    except OSError: continue
    k=[w for w in cmd.split() if w.startswith("--type=")]; k=k[0][7:] if k else "browser"
    for l in maps:
        if "darling-memory-entry" not in l: continue
        a,b=(int(x,16) for x in l.split()[0].split("-")); n=b-a; ino=l.split()[4]
        if n<100000: continue
        mem.seek(a); d=mem.read(min(n,20000000)); c=Counter(d[i:i+4].hex() for i in range(0,len(d)-4,4*37))
        print(k,p,l.split()[1],"inode",ino,"bytes",n,"colours",len(c),c.most_common(2))
        if n==1241088:
            with open(f"{out}/{k}-{ino}.ppm","wb") as f:
                f.write(b"P6 700 440 255\n"+b"".join(bytes((d[y*2816+x*4+2],d[y*2816+x*4+1],d[y*2816+x*4])) for y in range(440) for x in range(700)))

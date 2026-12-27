"""Links that 7-Zip unpacked as small text files become links again. Only where the text names a file beside it, inside the app.
What the archive itself calls an ordinary file stays one: FARM_PLAIN names a list of such paths, one a line, as they end (Tribler's library.dat holds the word "library.zip" and is no link; 26 December 2026).
It also leaves empty files for links that lead through another link: in a framework these are the names that Versions/Current has."""
import os,sys
from pathlib import Path
plain=set(Path(os.environ["FARM_PLAIN"]).read_text().splitlines()) if os.environ.get("FARM_PLAIN") else set()
for app in map(Path,sys.argv[1:]):
    app=app.resolve(); n=0; again=True
    while again:
        again=False
        for d,_,fs in os.walk(app):
            for f in fs:
                p=Path(d)/f
                if p.is_symlink(): continue
                if not p.stat().st_size and p.parent.suffix==".framework" and (p.parent/"Versions/Current"/f).exists(): p.unlink(); p.symlink_to("Versions/Current/"+f); n+=1; again=True; continue
                if not 0<p.stat().st_size<300 or f"{app.name}/{p.relative_to(app)}" in plain: continue
                t=p.read_bytes().rstrip(b"\n\0")
                if not t or b"\n" in t or b"\0" in t or t.startswith(b"/"): continue
                try: t=t.decode()
                except UnicodeDecodeError: continue
                q=Path(os.path.normpath(p.parent/t))
                if q!=p and app in q.parents and os.path.lexists(q): p.unlink(); p.symlink_to(t); n+=1; again=True
    print(app.name,n)

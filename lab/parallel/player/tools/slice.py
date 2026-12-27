#!/usr/bin/env python3
"""slice.py APP FROM TO: a piece of a recording, as a tree. In env.sh's setting. A helper, not checked further."""
import sys; sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..")); import play
p=play.Play(play.recordings()[sys.argv[1]]); a,b=int(sys.argv[2]),int(sys.argv[3])
for e in p.events[a:b]:
    d=0;u=e["up"]
    while u: d+=1;u=u["up"]
    print(e["n"],("."*d+" "+e["k"]+f" [{'super ' if e['super'] else ''}{e['cls'][:44]}{'#'+e['who'] if e['who'] else ''} {e['sel']}] {' '.join(x[:70] for x in e['args'][:4])} -> {(e['back'] or '')[:80]}").replace("\2","#"))

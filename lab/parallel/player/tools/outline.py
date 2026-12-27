#!/usr/bin/env python3
"""outline.py APP: the document and editing messages of a recording, as a tree. In env.sh's setting. A helper, not checked further."""
import sys; sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..")); import play,lzma,re,collections
a=sys.argv[1]; path=play.recordings()[a]; txt=lzma.open(path).read().decode("utf-8","replace").split("\n")
print(path, "runs",[i for i,l in enumerate(txt) if l.startswith("R")], len(txt)); print([l[:200] for l in txt if l.startswith("R")])
p=play.Play(path); T=[e["n"] for e in p.top]; print(len(p.events),"top",len(T))
want=re.compile(r"insertText|write|dataOf|readFrom|save|Save|open|Open|undo|redo|close:|Close|terminate|makeWindowControllers|addDocument|newDocument|setString|isDocumentEdited|updateChange|runModal|beginSheet|cut:|copy:|paste:|fileURL|setFileURL|changeText")
last=None
for e in p.events:
    if want.search(e["sel"]):
        d=0;u=e["up"]
        while u: d+=1;u=u["up"]
        s=f"{'  '*min(d,8)}{e['k']} [{e['cls'][:40]} {e['sel']}] {' '.join(x[:60] for x in e['args'][:4])} -> {(e['back'] or '')[:50]}"
        key=(e["k"],e["sel"])
        if key==last: continue
        last=key; print(e["n"],s.replace("\2","#"))

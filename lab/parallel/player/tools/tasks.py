#!/usr/bin/env python3
"""tasks.py: which open work recordings hold a whole task (writing, saving, typing, actions). In env.sh's setting. A helper, not checked further."""
import sys,os,collections; sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..")); import play
from concurrent.futures import ProcessPoolExecutor
W=("dataOfType:error:","fileWrapperOfType:error:","writeToURL:ofType:error:","writeToURL:ofType:forSaveOperation:originalContentsURL:error:","writeSafelyToURL:ofType:forSaveOperation:error:","saveDocument:","saveToURL:ofType:forSaveOperation:completionHandler:","writeToURL:atomically:","writeToFile:atomically:","writeToFile:atomically:encoding:error:","writeToURL:atomically:encoding:error:","writeToURL:options:error:","runModal","beginSheetModalForWindow:completionHandler:","undo","undo:","openDocument:","readFromData:ofType:error:","readFromURL:ofType:error:","initWithContentsOfURL:ofType:error:","performClose:","terminate:","save:","keyDown:","mouseDown:","insertText:replacementRange:","textDidChange:","controlTextDidChange:","windowWillClose:","windowShouldClose:","applicationWillTerminate:")
def f(a_f):
    a,f=a_f
    try: p=play.Play(f)
    except Exception as e: return a,None,None
    c=collections.Counter(); own=collections.Counter(); ev=0; top=collections.Counter()
    for e in p.events:
        if e["sel"] in W: c[e["k"]+" "+e["sel"]]+=1
        if e["k"]=="c" and e["sel"].endswith(":") and e["sel"].count(":")==1 and e["args"] and e["args"][0][:1]=="<" and ("NSMenuItem" in e["args"][0] or "Button" in e["args"][0]): own[e["sel"]]+=1
        if e["sel"]=="sendEvent:": ev+=1
    return a,len(p.events),(c,own,ev)
jobs=[(a,g) for a,g in play.recordings().items() if play.part(a)=="work" and play.numbered(g)]
with ProcessPoolExecutor(5) as ex: R=list(ex.map(f,jobs,chunksize=4))
import pickle; pickle.dump(R,open(__import__("os").environ["WORK"]+"/player/tasks.pickle","wb"))
key=lambda r: sum(v for k,v in r[2][0].items() if any(x in k for x in ("dataOfType","rite","save","fileWrapper")))
for a,n,(c,own,ev) in sorted([r for r in R if r[2]],key=lambda r:-key(r))[:45]: print(a,n,"ev",ev,dict(c.most_common(9)),"|",dict(own.most_common(6)))

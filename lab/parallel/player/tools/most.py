#!/usr/bin/env python3
"""most.py [N]: over all apps played, the wrong answers and missing callbacks that most apps share. In env.sh's setting. A helper, not checked further."""
import json,glob,collections,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")); import play
all_=[json.load(open(f)) for f in glob.glob(__import__("os").environ["WORK"]+"/player/*.json")]
r=play.causes(all_); s=lambda k:sum(x[k] for x in all_)
print(len(all_),s("messages"),s("asked"),s("same"),round(100*s("same")/s("asked"),2),s("came"),s("could"),collections.Counter(x[0] for x in r))
N=int(sys.argv[1]) if len(sys.argv)>1 else 40
for k in ("wrong answer","not called","called too often"):
    print("==",k)
    for x in [y for y in r if y[0]==k][:N if k!="called too often" else N//3]: print(x[1],x[2],*(("| mac",x[3][:60],"| here",x[4][:60]) if x[3] else ()))

"""split.py MESSAGEFILE [REGEX]: commits in TREE the hunks whose changed lines match REGEX (none: everything, new files too)."""
import re,subprocess,sys,os
T=os.path.expanduser('~/darling-tree'); g=lambda *a,**k: subprocess.run(['git','-C',T,*a],capture_output=True,text=True,**k)
if len(sys.argv)>2:
    d=g('diff','-U1').stdout; out=''; n=0
    for f in re.split(r'(?m)^(?=diff --git )',d)[1:]:
        head,*hunks=re.split(r'(?m)^(?=@@ )',f)
        k=[h for h in hunks if re.search(sys.argv[2],'\n'.join(l for l in h.split('\n') if l[:1] in '+-') )]
        n+=len(k)
        if k: out+=head+''.join(k)
    r=g('apply','--cached','--recount','--unidiff-zero','-',input=out); print(n,'hunks',r.stderr)
    for p in sys.argv[3:]: print(g('add',p).stderr)
else: g('add','-A')
print(g('-c','user.name=fix-foundation','-c','user.email=lane@localhost','commit','-q','-F',sys.argv[1]).stderr, g('log','--stat','-1','--format=%h %s').stdout)

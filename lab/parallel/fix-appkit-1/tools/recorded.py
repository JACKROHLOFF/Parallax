# rec.py REGEX : the recorded calls of macOS and ours (last whole run) that match "CLASS SIGN SELECTOR"
import lzma,re,sys,os
sys.path.insert(0,os.environ['P']+'/compat/calls'); 
code=open(os.environ['P']+'/compat/calls/against.py').read(); sys.argv,a=['x','appkit','-','-'],sys.argv
s={'__file__':os.environ['P']+'/compat/calls/against.py','__name__':'x'}; exec(code[:code.index('def odd(')],s)
mac=dict(l.split('\t',1) for l in lzma.open(os.environ['P']+'/compat/calls/macos/appkit.tsv.xz').read().decode('utf8','replace').split('\n') if '\t' in l)
import glob
ours=dict(l.rstrip('\n').split('\t',1) for l in open(a[2] if len(a)>2 else os.environ['WORK']+'/cur.tsv',errors='replace') if '\t' in l)
from pools import ARGUMENTS
from generate import APPKIT_ONLY
kinds=list(ARGUMENTS);vals=[list(ARGUMENTS[k]) for k in kinds]
def said(x):
    m=re.fullmatch(r'(\d+):(\d+)',x)
    return vals[int(m[1])][int(m[2])][:60] if m else x
for l in open(os.environ['WORK']+'/calls/appkit.cases'):
    f=l.rstrip('\n').split('\t')
    if ours.get(f[0]) and re.search(a[1],f"{f[1]} {f[2]}{f[3]}"):
        m,o=s['clean'](mac.get(f[0])),s['clean'](ours.get(f[0]))
        print(('=' if m==o else '!'),f"{f[2]}[{f[1]} {f[3]}] #{f[4]} {', '.join(map(said,f[5:]))}\n    {str(m)[:int(os.environ.get('W',230))]}"+('' if m==o else f"\n    {str(o)[:int(os.environ.get('W',230))]}"))

import lzma,sys,re
C='/srv/work//srv/parallax/lab/compat/calls/'; W='/root/bare-work/calls/'
sys.path.insert(0,C)
from pools import ARGUMENTS
from generate import APPKIT_ONLY
kinds=[k for k in ARGUMENTS if not APPKIT_ONLY.search(k+" "+" ".join(ARGUMENTS[k][:1]))]; values=[[v for v in ARGUMENTS[k] if not APPKIT_ONLY.search(v)] for k in kinds]
def said(a):
    m=re.fullmatch(r"(\d+):(\d+)",a); return values[int(m[1])][int(m[2])] if m else a
mac=dict(l.split('\t',1) for l in lzma.open(C+'macos/foundation.tsv.xz','rt').read().splitlines())
dar=dict(l.split('\t',1) for l in open(W+'foundation.tsv',errors='replace').read().splitlines() if '\t' in l)
for l in open(W+'foundation.cases'):
    p=l.rstrip().split('\t')
    if p[1]==sys.argv[1] and re.search(sys.argv[2],p[3]): print(p[2]+p[3][:40],'#'+p[4],', '.join(said(a)[:50] for a in p[5:]),'|',(mac.get(p[0]) or 'ends')[:int(sys.argv[3]) if len(sys.argv)>3 else 130], '' if mac.get(p[0])==dar.get(p[0]) else '| D '+(dar.get(p[0]) or 'ends')[:130])

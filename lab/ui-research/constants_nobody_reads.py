# Constants that apps link and that Darling's source mentions nowhere but in their definition: nobody reads them, so whatever an app says with them is lost.
# Usage: NEEDS=dir-of-unpacked-needs-json python3 -I constants_nobody_reads.py SRC   (SRC: the merged tree's src, from research/forecast/get_tree.sh). Prints: apps, mentions, name, file, some apps.
# Blind spots: a constant read only through its literal text shows up here though it works; one that is read and then dropped does not.
import re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import counts
use=collections.defaultdict(set)
libs=re.compile(r'(AppKit|QuartzCore|CoreGraphics|CoreText|ImageIO|UIFoundation|CoreImage|HIToolbox)')
for app,d in counts.J.items():
    for k in('hard','weak'):
        v=d.get(k)
        if isinstance(v,dict):
            for l,ss in v.items():
                if libs.search(l):
                    for s in ss:
                        s=s.lstrip('_')
                        if re.match(r'(NS|kCA|kCG|kCT|kCI|NSAccessibility)[A-Z]\w+$',s): use[s].add(app)
files=collections.defaultdict(set); word=re.compile(rb'\b(?:NS|kCA|kCG|kCT|kCI)[A-Z]\w+')
os.chdir(sys.argv[1])
for root in ['external/cocotron','frameworks','private-frameworks']:
    for dp,dn,fn in os.walk(root):
        if '/tests' in dp or '/include' in dp: continue
        for f in fn:
            if f.endswith(('.m','.mm','.c','.cpp','.swift')):
                b=open(os.path.join(dp,f),'rb').read(); c=collections.Counter(word.findall(b))
                for w,n in c.items(): files[w.decode()].add((os.path.join(dp,f),n))
out=[]
for s,a in use.items():
    # variables only: a definition 'NSString *const X =' somewhere
    fs=files.get(s,())
    tot=sum(n for _,n in fs)
    if tot<=1: out.append((len(a),tot,s,[f for f,_ in fs][:1],sorted(a)[:4]))
for x in sorted(out,key=lambda x:-x[0]):
    if not re.search(r'Notification$|Accessibility',x[2]) and x[0]>=8: print(*x)

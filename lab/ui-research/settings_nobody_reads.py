# Settings that apps make (setX:) and that Darling only stores: the value is kept, its getter gives it back, and nothing else ever looks at it. A test that sets and reads back passes, and so does the scan for empty methods.
# Usage: NEEDS=dir-of-unpacked-needs-json python3 -I settings_nobody_reads.py SRC [LEAST_APPS]   (SRC: the merged tree's src). Prints tab separated: apps that send it, class, setter, field, file and line, some apps.
# Blind spots: a getter called by performSelector, bindings or key-value coding counts as unread; `apps` counts a selector, whichever class it was meant for. Every line is a lead to be read in source, not a finding.
import re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import counts
os.chdir(sys.argv[1]); least=int(sys.argv[2]) if len(sys.argv)>2 else 10
sent=collections.defaultdict(set)
for a,d in counts.J.items():
    for s in counts.flat(d.get('sent')):
        if re.match(r'set[A-Z]\w*:$',s): sent[s].add(a)
texts={}
for root in ['external/cocotron','frameworks','private-frameworks']:
    for dp,_,fn in os.walk(root):
        if '/tests' in dp: continue
        for f in fn:
            if f.endswith(('.m','.mm')):
                p=os.path.join(dp,f); texts[p]=open(p,errors='ignore').read()
strip=re.compile(r'//[^\n]*|/\*.*?\*/',re.S); clean={p:strip.sub(lambda m:re.sub(r'[^\n]',' ',m.group()),t) for p,t in texts.items()}
word=re.compile(r'\b\w+\b'); whole=collections.Counter(); byclass=collections.defaultdict(collections.Counter)
methods=[]
impl=re.compile(r'^@implementation\s+(\w+)|^[-+]\s*\([^)]*\)?[^\n{;]*(?:\n[^\n{;]*){0,6}\{|^@end',re.M)
for p,t in clean.items():
    whole.update(word.findall(t)); cls=None; marks=[]
    for m in impl.finditer(t):
        if m.group(1): cls=m.group(1); continue
        if m.group().startswith('@end'): marks.append((m.start(),None,None)); continue
        head=re.sub(r'\([^()]*(?:\([^()]*\)[^()]*)*\)','',m.group()); sel=''.join(re.findall(r'\w+:',head)) or (re.findall(r'\w+',head) or [''])[0]
        marks.append((m.start(),cls,sel))
    for i,(s,c,sel) in enumerate(marks):
        if c: methods.append((c,sel,t[s:marks[i+1][0] if i+1<len(marks) else len(t)],p,t.count('\n',0,s)+1))
fieldword=re.compile(r'\b_[a-z]\w*'); infield=collections.defaultdict(list)
for c,sel,b,p,l in methods:
    for w in set(fieldword.findall(b)): infield[w].append((c,sel))
quiet=re.compile(r'^(init|dealloc$|encodeWithCoder:|copyWithZone:|mutableCopyWithZone:|isEqual|hash$|description|finalize$|debugDescription|replacementObject|_init|awakeFromNib)')
getcall={}
for p,t in clean.items():
    for g in re.findall(r'(?:[\]\w)]\s+|\.)([a-z]\w*)\s*[\];,)=!<>&|?.+*-]',t): getcall[g]=getcall.get(g,0)+1
out=[]
for c,sel,b,p,l in methods:
    if sel not in sent or len(sent[sel])<least: continue
    body=b[b.index('{')+1:]
    fs=[f for f in re.findall(r'(_[a-z]\w*)\s*(?:=[^=]|\.\w+\s*=[^=])',body)]
    if not fs or len([x for x in body.split(';') if x.strip(' \n}')])>4 or re.search(r'\[\s*(self|_\w+|super)\s+(?!release|autorelease|copy|retain|will|did)\w+',body): continue
    f=fs[-1]; name=sel[3:-1]; g=name[0].lower()+name[1:]; own={sel,g,'is'+name,name}
    if any(s not in own and not quiet.match(s) for _,s in infield[f]): continue
    calls=getcall.get(g,0)+getcall.get('is'+name,0)
    out.append((len(sent[sel]),c,sel,f,f'{p}:{l}',calls,' '.join(sorted(sent[sel])[:5])))
for x in sorted(set(out),key=lambda x:(-x[0],x[1])): print(*x,sep='\t')

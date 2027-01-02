"""mentions.py: where Darling's whole source already speaks of each missing C, Objective-C or Swift name (headers often declare what no library has)."""
import json,re,subprocess,collections
cases=json.load(open('/srv/camp/cases.json')); ids=set()
def plain(n,d,what):
    m=re.match(r'_OBJC_(?:META)?CLASS_\$_(\w+)',n)
    if m: return m[1]
    if n.startswith('_$s'): return what.split('.')[-1]
    return n[1:].split('$')[0] if n.startswith('_') else n
for c in cases:
    c['plain']=sorted({plain(n,d,c['what']) for _,n,d in c['names'] if n!='(the library)'}); ids|=set(c['plain'])
ids={i for i in ids if len(i)>5}; open('/srv/camp/ids.txt','w').write('\n'.join(sorted(ids)))
r=subprocess.run("grep -rnwoF -f /srv/camp/ids.txt --include=*.h --include=*.m --include=*.mm --include=*.c --include=*.cpp --include=*.swift --include=*.exp --include=*.cmake src/frameworks src/private-frameworks src/external/cocotron src/external/foundation src/external/corefoundation src/external/swift/overlays src/external/OpenSwiftUI/Sources src/lib* src/CoreAudio src/external/IOKitUser src/external/Security Developer basic-headers framework-include framework-private-include 2>/dev/null | sort -u",shell=True,cwd='/srv/camp/src/darling',capture_output=True,text=True,errors='replace').stdout
hits=collections.defaultdict(list)
for l in r.splitlines():
    f,n,i=l.split(':',2); hits[i].append([f,int(n)])
json.dump(hits,open('/srv/camp/mentions.json','w')); json.dump(cases,open('/srv/camp/cases.json','w'),indent=0)
print(len(ids),'names',len(hits),'mentioned'); print([(i,len(h),h[0][0]) for i,h in list(hits.items())[:12]])

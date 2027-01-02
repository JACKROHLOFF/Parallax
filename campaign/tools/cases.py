"""cases.py: missing names -> repair cases. One case is one declaration (a type with its metadata and conformances, or one overload family of a function). Value: what it is worth for the apps that lack it:
for each app 1/(number of cases the app lacks), so what finishes an app counts more than one of thirty."""
import json,re,subprocess,collections,sys
T='/nix/store/xc1xblswr5z9ndzsmkcnwyh013a7xfxk-swift-toolchain-6.3.3/usr/bin/swift-demangle'
d=json.load(open('/srv/camp/demand.json')); g=json.load(open('/srv/camp/gaps-dev.json'))
need=collections.defaultdict(set)
for l,n,a in d['names']:
    need[l,n]|={'r:'+x for x in a}
for app,gs in g.items():
    for k,n,l,h in gs: need[l,'(the library)' if k=='library' else n].add('d:'+app)
names=sorted({n for _,n in need if n.startswith('_$s')})
out=subprocess.run(['sudo','podman','exec','-i','camp-build',T,'-compact'],input='\n'.join(names),capture_output=True,text=True).stdout.splitlines()
dem=dict(zip(names,out)); assert len(out)==len(names),(len(out),len(names))
def key(l,n):
    fw=l.split('/')[-1]
    if n=='(the library)': return fw,'library'
    if n in dem:
        t=dem[n].replace('<<opaque return type of ','').replace('->','→')
        t=re.sub(r'^.*? for (?=\(extension|static|[\w_]+\.|<|__C)','',t) if re.match(r'(opaque type|nominal|type meta|async function|protocol (wit|con|des)|enum case|metaclass|value wit|class meta|method|property|dispatch|lazy|assoc|default|base|direct)',t) else t
        while (u:=re.sub(r'<[^<>]*>','',t))!=t: t=u
        t=re.sub(r'\(extension in \w+\):','',t); t=re.sub(r'\bstatic |\benum case for ','',t).strip()
        h=re.match(r'[\w.]+',t); h=h[0].strip('.') if h else t[:60]
        h=re.sub(r'\.(getter|setter|modify|read)$','',h); h=re.sub(r'^([\w.]*\.[A-Z]\w*)\.init$',r'\1',h); return fw,re.sub(r'\.(auxiliaryTop)(Left|Right)Area$',r'.\1Areas',h)
    m=re.match(r'_OBJC_(?:META)?CLASS_\$_(\w+)|_OBJC_IVAR_\$_(\w+)\.',n)
    if m: return fw,m[1] or m[2]
    p=re.match(r'_((?:sqlite3_snapshot|CSIdentity|CGS[A-Z][a-z]+|MT[A-Z][a-z]+|[A-Z]{2,4}[a-z]+|[a-z]+_[a-z]+)?)',n)
    return fw,(p[1]+'*' if p and p[1] else n)
cases=collections.defaultdict(lambda:dict(names=[],apps=set()))
for (l,n),a in need.items():
    c=cases[key(l,n)]; c['names'].append([l,n,dem.get(n,n)]); c['apps']|=a
per=collections.Counter(a for c in cases.values() for a in c['apps'])
rows=[]
for (fw,h),c in cases.items():
    rows.append(dict(lib=fw,what=h,names=sorted(c['names']),apps=sorted(c['apps']),value=round(sum(1/per[a] for a in c['apps']),3)))
rows.sort(key=lambda r:-r['value'])
for i,r in enumerate(rows): r['id']=f"c{i:03d}"
json.dump(rows,open('/srv/camp/cases.json','w'),indent=0); print(len(rows),'cases'); 
print('apps by number of cases they lack',sorted(collections.Counter(per.values()).items())[:12])
for r in rows[:int(sys.argv[1])]: print(r['id'],r['value'],len(r['apps']),r['lib'],r['what'][:70],len(r['names']))

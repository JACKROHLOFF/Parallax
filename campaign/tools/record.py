import json,os,re,glob,collections,shutil,sys
P=os.path.expanduser('~/Parallax-Offload/'); R='campaign/repairs/'; done=set(json.load(open('/private/tmp/claude-501/s/802153305906/scratchpad/applied.json'))['done']); drop={'c052.b1':'needs a framework that the library does not link','c054.c1':'declares what c039 brings','c058.c1':'declares what c056 brings','c098.b1':'declares what c095 brings','c094.c1':'declares what c095 brings','c101.b1':'the same function as c100','c105.b1':'contained in c104','c044.b1':'contained in c045','c083.b1':'compiles, but does not export its class','c084.b1':'compiles, but does not export its class'}
au=json.load(open(P+'w1/authors.json')); acc=json.load(open(P+'w1/accepted.json')); shutil.rmtree(R+'free-models',ignore_errors=True); os.makedirs(R+'free-models')
name={'nvidia/nemotron-3-ultra-550b-a55b':'Nemotron 3 Ultra','z-ai/glm-5.3:free (OpenRouter)':'GLM 5.3','z-ai/glm-5.3-flash':'GLM 5.3 Flash'}; rows=[]
for n in sorted(done):
    i,s=n.split('.'); w='w1' if i[0]=='c' else 'b1'; t=open(f'{P}{w}/ctx/{i}.md').readline().strip().split(': ',1)[1]; rv=''
    f=f'{P}w1/review/{n}.json'
    if w=='w1': rv=json.loads(re.search(r'\{.*\}',open(f).read(),re.S)[0])['verdict']
    apps=re.search(r'(\d+) of the Mac',open(f'{P}{w}/ctx/{i}.md').read())
    body=open(f'{P}{w}/out/{n}.md').read(); shutil.copy(f'{P}{w}/out/{n}.md',R+'free-models/')
    rows.append((n,t,name[au[n]],{'a1':1,'b1':1,'a1n':1,'c1':2,'a3':3}[s],rv or 'read by Claude',apps[1] if apps else '',drop.get(n,'')))
json.dump([dict(zip(('file','what','author','attempt','review','apps_that_need_it','removed_because'),r)) for r in rows],open(R+'free-models.json','w'),indent=1)
print(len(rows),collections.Counter(r[2] for r in rows if not r[6]),collections.Counter(r[3] for r in rows if not r[6]),collections.Counter(r[4] for r in rows if not r[6]))

for st,c in (('in the build',[r for r in rows if not r[6]]),('removed',[r for r in rows if r[6]])): print(st,len(c))

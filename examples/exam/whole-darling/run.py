"""whole.py LIST OUT: runs tests of Darling's own in a Darling that was built and started, twice each. LIST: names below src, one a line."""
import collections,os,re,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
W='/srv/fresh'; SRC=f'{W}/src/darling'; IMG='localhost/fresh-test'; CC=f'{W}/skill/darling-guest-testing/scripts/guest-cc.sh'; V=os.environ['V']; TAG=os.environ['TAG']; RUNS=int(os.environ.get('RUNS',1)); LIMIT=int(os.environ.get('LIMIT',30)); BASE=int(os.environ.get('BASE',150))
names=[l.split('\t')[0].strip() for l in open(sys.argv[1]) if l.strip()]; OUT=os.path.abspath(sys.argv[2]); os.makedirs(OUT,exist_ok=True); N=min(int(os.environ.get("N",6)),len(names)); T0=time.time()
def sh(*a,**k): return subprocess.run(a,capture_output=True,text=True,errors='replace',stdin=subprocess.DEVNULL,**k)
FW=['Foundation','AppKit','CoreFoundation','CFNetwork','CoreGraphics','CoreText','QuartzCore','CoreServices','ApplicationServices','CoreData','Security','SystemConfiguration','IOKit','ImageIO','Accelerate','Accessibility','Metal','OpenGL','Carbon','UniformTypeIdentifiers','JavaScriptCore','WebKit','DiskArbitration','ColorSync','CoreVideo','CoreImage','CoreAudio','AudioToolbox','AVFoundation','LocalAuthentication','UserNotifications','PDFKit','Quartz','SceneKit','SwiftUI','CoreMedia','NaturalLanguage','Network','CoreLocation','Contacts','EventKit']
def program(i,n): return f"{OUT}/{i:03d}-"+re.sub(r'\W','_',os.path.basename(n))
def build(box,i,n):
    p=f'{SRC}/src/{n}'
    if not os.path.exists(p): return 'not in this version'
    t=open(p,errors='replace').read(); stem=p[:p.rindex('.')]; 
    if os.path.exists(stem+'.sh'): return 'has a script'
    head='\n'.join(t.splitlines()[:40]); flags=re.findall(r'(?<=\s)-(?:fobjc-arc|fno-objc-arc|std=\S+|D\w+(?:=\w+)?|fobjc-weak|ObjC|l[a-zA-Z][\w.]*)(?=\s|$)',head); fw=set(re.findall(r'-framework (\w+)',head))|{x for x in re.findall(r'#\s*(?:import|include)\s*<(\w+)/',t) if x in FW}|{x for x in re.findall(r'@import (\w+)',t) if x in FW}
    if re.search(r'private-include|_Private|/private|-I ?\S*AppKit/private',head+t): flags+=[x for f in os.listdir(f'{SRC}/src/external/cocotron') for x in [f'-I{SRC}/src/external/cocotron/{f}/private-include'] if os.path.isdir(x[2:])]
    r=sh('sudo','podman','exec','-e',f'DARLING_SRC={SRC}','-e',f'DARLING_BUILD={W}/build','-e',f'DARLING_ROOT={W}/variants/without/libexec/darling',box,'timeout','120','bash',CC,'-o',program(i,n),p,'-w',*flags,*sum((['-framework',f] for f in sorted(fw)),[]),'-lobjc')
    open(program(i,n)+'.build.txt','w').write(r.stdout+r.stderr); return '' if r.returncode==0 and os.path.exists(program(i,n)) else "doesn't compile"
def side(k):
    box=f'whole-{TAG}-{k}'; sh('sudo','podman','rm','-f',box); sh('sudo','podman','run','-d','--name',box,'--privileged','--pids-limit','-1','--ulimit','nofile=65536:65536','-v',f'{V}:/opt/darling:ro,suid','-v',f'{W}:{W}:ro','-v',f'{OUT}:{OUT}',IMG,'sleep','infinity')
    sh('sudo','podman','exec',box,'bash','-c','useradd -m guest; mkdir -p /prefix; chown guest /prefix'); sh('sudo','podman','exec','-d','-u','guest',box,'Xvfb',f':{BASE+k}','-screen','0','1920x1200x24','-nolisten','tcp'); time.sleep(2)
    def guest(sec,*a): return sh('sudo','podman','exec','-u','guest','-e','DPREFIX=/prefix/p','-e',f'DISPLAY=:{BASE+k}',box,'timeout','-s','KILL',str(sec),'/opt/darling/bin/darling','shell',*a)
    s=[guest(120,'/usr/bin/true').returncode for _ in range(2)]; rows=[]
    if s[-1]: return [('',f'box {k} doesn\'t start {s}','','')]
    for i,n in list(enumerate(names))[k::N]:
        why=build(box,i,n)
        if why: rows.append((n,why,'','')); continue
        ends,said=[],''
        for r in range(RUNS):
            x=guest(LIMIT,'/Volumes/SystemRoot'+program(i,n)); txt=x.stdout+x.stderr; open(program(i,n)+f'.{r+1}.txt','w').write(txt); ends.append(str(x.returncode)); said=said or ' | '.join([l.strip() for l in txt.splitlines() if re.search('FAIL|fail|exception|SKIP',l)][:3] or txt.splitlines()[-2:]) if x.returncode else said
        rows.append((n,'ran',' '.join(ends),re.sub(r'[\t\n]',' ',said)[:300]))
        open(f'{OUT}/part-{k}.tsv','w').write(''.join('\t'.join(r)+'\n' for r in rows))
    sh('sudo','podman','rm','-f','-t','3',box); return rows
with ThreadPoolExecutor(N) as p: rows=sorted(sum(p.map(side,range(N)),[]))
open(f'{OUT}/whole.tsv','w').write(''.join('\t'.join(r)+'\n' for r in rows)); c=collections.Counter(('passes' if set(r[2].split())=={'0'} else 'fails each time' if '0' not in r[2].split() else 'changes') if r[1]=='ran' else r[1] for r in rows); print(dict(c),f'{time.time()-T0:.0f} s')

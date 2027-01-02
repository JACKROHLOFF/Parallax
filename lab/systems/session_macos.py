"""mactask.py APP.app SCRIPT.json OUT: the steps of a task script (as task_inside.py) in the macOS machine. Runs inside that machine."""
import json,subprocess,sys,time,os,plistlib,shutil
app,script,out=sys.argv[1],json.load(open(sys.argv[2])),sys.argv[3]; home=os.path.expanduser('~'); os.makedirs(out,exist_ok=True)
info=plistlib.load(open(app+'/Contents/Info.plist','rb')); exe=info['CFBundleExecutable']; bid=info['CFBundleIdentifier']
hand=subprocess.Popen(['/private/tmp/lab/hand'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
def h(c): hand.stdin.write(c+'\n'); return json.loads(hand.stdout.readline() or 'null')
def win():
    w=[x for x in h('windows') if x['app']!='Finder']; return max(w,key=lambda x:x['area'][2]*x['area'][3]) if w else None
def place(state,text):
    """Where on the screen the control with this text is: the middle of it, in the front window first."""
    for w in state.get('windows',[]):
        for v in w['views']:
            if v.get('seen') and text in(v.get('text'),v.get('hint'),v.get('id')): return w['at'][0]+v['f'][0]+v['f'][2]/2,w['at'][1]+v['f'][1]+v['f'][3]/2
        for r,t,x,y,a,b in w.get('spoken',[]):
            if t==text and 'Button' in r: return x+a/2,y+b/2
def ran_on():
    import platform; return 'macOS '+platform.mac_ver()[0]+' '+platform.machine()
def evidence(f):
    """A file, exactly: its length, its hash, and its text if it is one."""
    import hashlib; raw=f.read_bytes(); one={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    if len(raw)<400000:
        try: one['text']=raw.decode('utf-8')
        except UnicodeDecodeError: pass
    return one
def kept(home):
    """Every file of the home folder, exactly, and those that couldn't be read. Caches, logs and what belongs to the system are left out, by their place alone."""
    import pathlib; home=pathlib.Path(home); r={}; unread=[]
    for f in sorted(home.rglob('*')):
        n=str(f.relative_to(home))
        if any(x.startswith('.') for x in f.relative_to(home).parts) or n.startswith(('Library/Caches/','Library/Logs/','Library/Saved Application State/','Library/Biome/','Library/Metadata/')) or (n.startswith('Library/') and ('com.apple.' in n or n.startswith('Library/Daemon Containers/'))): continue
        if f.is_symlink() or not f.is_file(): continue
        try: r[n]=evidence(f)
        except OSError: unread.append(n)
    return r,unread
def crashes_in(path):
    """What the recorder inside the application wrote when it crashed, also if the exit code says nothing of it."""
    try: return [l.strip()[:300] for l in open(path,errors='replace') if l.startswith('CRASH signal') or 'terminating due to uncaught exception' in l or 'Terminating app due to uncaught exception' in l][:5]
    except OSError: return ['the log is missing']
def about(script,launches,home,before):
    """What a session has to tell, for parallax twin."""
    after,unread=kept(home)
    return dict(recorder=2,**{'ran on':ran_on()},script=script,launches=launches,home=str(home),kept={n:x for n,x in after.items() if before.get(n)!=x},gone=[n for n in before if n not in after],unread=unread)
BEFORE=kept(home)[0]; rep=[]
for n,steps in enumerate(script,1):
    sd=out+f'/state{n}'; os.makedirs(sd,exist_ok=True); P=subprocess.Popen([app+'/Contents/MacOS/'+exe],env={**os.environ,'DYLD_INSERT_LIBRARIES':'/private/tmp/lab/state.dylib','STATE_DIR':os.path.abspath(sd)},stdout=open(out+f'/log{n}.txt','w'),stderr=subprocess.STDOUT); did=[]; time.sleep(1); subprocess.run(['osascript','-e',f'tell application id "{bid}" to activate'],capture_output=True)
    pid=lambda: P.poll() is None
    for s in steps:
        k=s[0]; r=None
        if k=='wait': time.sleep(s[1])
        elif k=='key': h('key '+s[1]); time.sleep(.2)
        elif k=='type': h('type '+s[1])
        elif k in('click','dclick'):
            w=win(); x,y=w['area'][:2] if w else (0,0); h(f'move {x+s[1]} {y+s[2]}'); h('double' if k=='dclick' else 'click'); time.sleep(.3)
        elif k=='press':
            n_=f'press{len(did)}'; open(f'{sd}/ask-{n_}','w').close(); r=False
            for _ in range(60):
                if os.path.exists(f'{sd}/{n_}.json'): break
                time.sleep(.1)
            try: at=place(json.load(open(f'{sd}/{n_}.json')),s[1]); os.remove(f'{sd}/{n_}.json')
            except OSError: at=None
            if at: h(f'move {int(at[0])} {int(at[1])}'); time.sleep(.1); h('click'); time.sleep(.4); r=True
        elif k=='shot': w=win(); a=w['area'] if w else [0,0,1400,900]; r=h(f"png {out}/{s[1]}.png {a[0]} {a[1]} {a[2]} {a[3]} 1"); r=bool(w)
        elif k=='state':
            open(f'{sd}/ask-{s[1]}','w').close(); r=False
            for _ in range(60):
                if os.path.exists(f'{sd}/{s[1]}.json'): r=True; break
                time.sleep(.1)
        elif k=='windows': r=[(x['title'],x['area']) for x in h('windows') if x['app']!='Finder']
        elif k=='plist':
            subprocess.run(['defaults','read',bid],capture_output=True); q=subprocess.run(['defaults','export',bid,'-'],capture_output=True).stdout
            try: d=plistlib.loads(q); r={a:repr(b)[:160] for a,b in d.items() if any(w in a.lower() for w in s[1].split('|'))}
            except Exception as e: r=repr(e)
        elif k=='find':
            g=subprocess.run(['grep','-rlaF','--',s[1],home+'/Documents',home+'/Library/Containers',home+'/Library/Application Support',home+'/Library/Caches'],capture_output=True,text=True).stdout.split('\n'); r=[x.replace(home,'~') for x in g if x][:8]
        did.append([s,bool(pid()),r])
    alive=bool(pid()); end=P.poll()
    if alive:
        h('key cmd+q')
        try: end=P.wait(12)
        except subprocess.TimeoutExpired: end='killed'; P.kill(); P.wait()
    rep.append(dict(alive_until_quit=alive,exit=end,crashes=crashes_in(out+f'/log{n}.txt'),steps=did))
json.dump(about(script,rep,home,BEFORE),open(out+'/session.json','w'))
print('RESULT '+json.dumps(rep))

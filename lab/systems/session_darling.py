"""task_inside.py APP SCRIPT.json OUT: one real task in one app, with real X keyboard and mouse events, over several launches that share a home folder.
SCRIPT: [[step...], [step...]] one list a launch. Steps: ["wait",s] ["key","ctrl+n"] ["type","text"] ["click",x,y] ["shot","name"] ["quit"] ["find","text"] (which files of the home hold the text)"""
import ctypes,ctypes.util,json,os,subprocess,sys,time,signal
from pathlib import Path
sys.path.insert(0,'/parallax'); from parallax import runner,screen
app,script,out=Path(sys.argv[1]),json.load(open(sys.argv[2])),sys.argv[3]; home=Path('/prefix/home'); (home/'Library/Preferences').mkdir(parents=True,exist_ok=True)
X=ctypes.CDLL(ctypes.util.find_library('X11')); T=ctypes.CDLL('/camp/libXtst.so.6'); X.XOpenDisplay.restype=ctypes.c_void_p; X.XStringToKeysym.restype=ctypes.c_ulong
import shutil as _sh
_Popen=subprocess.Popen
def _big(c,*a,**k): return _Popen([('1728x1117x24' if x=='1280x800x24' else x) for x in c] if isinstance(c,list) and c and c[0]=='Xvfb' else c,*a,**k)
screen.subprocess.Popen=_big
NAMES={'return':'Return','escape':'Escape','tab':'Tab','delete':'BackSpace','space':'space','up':'Up','down':'Down','left':'Left','right':'Right',' ':'space','.':'period',',':'comma','-':'minus','#':'numbersign','!':'exclam',':':'colon','/':'slash','\n':'Return','_':'underscore','=':'equal',"'":'apostrophe','*':'asterisk','(':'parenleft',')':'parenright'}
def place(state,text):
    """Where on the screen the control with this text is: the middle of it, in the front window first."""
    for w in state.get('windows',[]):
        for v in w['views']:
            if v.get('seen') and text in(v.get('text'),v.get('hint'),v.get('id')): return w['at'][0]+v['f'][0]+v['f'][2]/2,w['at'][1]+v['f'][1]+v['f'][3]/2
        for r,t,x,y,a,b in w.get('spoken',[]):
            if t==text and 'Button' in r: return x+a/2,y+b/2
def ran_on():
    import hashlib; L=Path('/opt/darling/libexec/darling/System/Library'); return 'Darling '+' '.join(hashlib.sha256((L/x).read_bytes()).hexdigest()[:12] for x in('Frameworks/AppKit.framework/Versions/C/AppKit','Frameworks/Foundation.framework/Versions/C/Foundation','PrivateFrameworks/UIFoundation.framework/Versions/A/UIFoundation'))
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
def words(c): return [c]
BEFORE=kept(str(home))[0]; report=dict(app=app.stem,launches=[])
with screen.Display() as disp:
    d=ctypes.c_void_p(X.XOpenDisplay(disp.name.encode()))
    def code(sym): return X.XKeysymToKeycode(d,ctypes.c_ulong(X.XStringToKeysym(sym.encode())))
    def press(k,down): T.XTestFakeKeyEvent(d,k,down,0); X.XFlush(d); time.sleep(.012)
    def combo(s):
        ks=[code({'cmd':'Super_L','ctrl':'Control_L','shift':'Shift_L','alt':'Alt_L'}.get(x,NAMES.get(x,x))) for x in s.split('+')]
        for k in ks: press(k,1)
        for k in reversed(ks): press(k,0)
        time.sleep(.15)
    def typed(t):
        for ch in t:
            sym=NAMES.get(ch,ch); k=code(sym); sh=ch.isupper() or ch in '#!:_*()'
            if sh: press(code('Shift_L'),1)
            press(k,1); press(k,0)
            if sh: press(code('Shift_L'),0)
            time.sleep(.02)
    for n,steps in enumerate(script,1):
        layer=runner.Layer.darling('/opt/darling/bin/darling',Path('/prefix/p')); sd=Path(f'{out}-state{n}'); sd.mkdir(exist_ok=True); sd.chmod(0o777); env={k:'/Volumes/SystemRoot'+str(home) for k in('HOME','CFFIXED_USER_HOME')}|{'DYLD_INSERT_LIBRARIES':'/Volumes/SystemRoot/camp/state.dylib','STATE_DIR':'/Volumes/SystemRoot'+str(sd)}
        log=open(f'{out}-{n}.log','wb'); p=subprocess.Popen(layer.words(runner.executable(app),env),stdin=subprocess.DEVNULL,stdout=log,stderr=log,env={**os.environ,**layer.variables,'DISPLAY':disp.name},start_new_session=True); did=[]
        for s in steps:
            k=s[0]; r=None
            if k=='wait': time.sleep(s[1])
            elif k=='key': combo(s[1])
            elif k=='type': typed(s[1])
            elif k in('click','dclick'):
                T.XTestFakeMotionEvent(d,-1,s[1],s[2],0); X.XFlush(d); time.sleep(.15)
                for _ in range(2 if k=='dclick' else 1): T.XTestFakeButtonEvent(d,1,1,0); X.XFlush(d); time.sleep(.05); T.XTestFakeButtonEvent(d,1,0,0); X.XFlush(d); time.sleep(.08)
                time.sleep(.3)
            elif k=='press':
                n_=f'press{len(did)}'; (sd/f'ask-{n_}').touch(); r=False; at=None
                for _ in range(80):
                    if (sd/f'{n_}.json').exists(): at=place(json.loads((sd/f'{n_}.json').read_text()),s[1]); (sd/f'{n_}.json').unlink(); break
                    time.sleep(.1)
                if at:
                    T.XTestFakeMotionEvent(d,-1,int(at[0]),int(at[1]),0); X.XFlush(d); time.sleep(.15); T.XTestFakeButtonEvent(d,1,1,0); X.XFlush(d); time.sleep(.06); T.XTestFakeButtonEvent(d,1,0,0); X.XFlush(d); time.sleep(.4); r=True
            elif k=='shot':
                pic=disp.picture(); r=bool(pic)
                if pic: Path(f'{out}-{s[1]}.png').write_bytes(pic.png())
            elif k=='state':
                (sd/f'ask-{s[1]}').touch(); r=False
                for _ in range(80):
                    if (sd/f'{s[1]}.json').exists(): r=True; break
                    time.sleep(.1)
            elif k=='windows': r=len(disp.places() or [])
            elif k=='plist':
                import plistlib; r={}
                for f in home.rglob('*.plist'):
                    try: d_=plistlib.loads(f.read_bytes()); r[str(f.relative_to(home))]={a:repr(b)[:160] for a,b in d_.items() if any(w in a.lower() for w in s[1].split('|'))}
                    except Exception as e: r[str(f)]=repr(e)[:80]
            elif k=='find':
                g=subprocess.run(['grep','-rlaF','--',s[1],str(home)],capture_output=True,text=True).stdout.split('\n'); r=[x.replace(str(home),'~') for x in g if x][:8]
            did.append([s,p.poll(),r])
            if p.poll() is not None and k not in('find','quit'): break
        alive=p.poll() is None; end=p.poll()
        if alive:
            combo('cmd+q'); 
            try: end=p.wait(10)
            except subprocess.TimeoutExpired: end='killed'; os.killpg(p.pid,signal.SIGKILL); p.wait()
        report['launches'].append(dict(alive_until_quit=alive,exit=end,crashes=crashes_in(f'{out}-{n}.log'),steps=did))
Path(f'{out}-session.json').write_text(json.dumps(about(script,report['launches'],home,BEFORE)))
print('RESULT '+json.dumps(report))

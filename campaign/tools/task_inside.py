"""task_inside.py APP SCRIPT.json OUT: one real task in one app, with real X keyboard and mouse events, over several launches that share a home folder.
SCRIPT: [[step...], [step...]] one list a launch. Steps: ["wait",s] ["key","ctrl+n"] ["type","text"] ["click",x,y] ["shot","name"] ["quit"] ["find","text"] (which files of the home hold the text)"""
import ctypes,ctypes.util,json,os,subprocess,sys,time,signal
from pathlib import Path
sys.path.insert(0,'/parallax'); from parallax import runner,screen
app,script,out=Path(sys.argv[1]),json.load(open(sys.argv[2])),sys.argv[3]; home=Path('/prefix/home'); (home/'Library/Preferences').mkdir(parents=True,exist_ok=True)
X=ctypes.CDLL(ctypes.util.find_library('X11')); T=ctypes.CDLL('/camp/libXtst.so.6'); X.XOpenDisplay.restype=ctypes.c_void_p; X.XStringToKeysym.restype=ctypes.c_ulong
NAMES={' ':'space','.':'period',',':'comma','-':'minus','#':'numbersign','!':'exclam',':':'colon','/':'slash','\n':'Return','_':'underscore','=':'equal',"'":'apostrophe','*':'asterisk','(':'parenleft',')':'parenright'}
def words(c): return [c]
report=dict(app=app.stem,launches=[])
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
        layer=runner.Layer.darling('/opt/darling/bin/darling',Path('/prefix/p')); env={k:'/Volumes/SystemRoot'+str(home) for k in('HOME','CFFIXED_USER_HOME')}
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
            elif k=='shot':
                pic=disp.picture(); r=bool(pic)
                if pic: Path(f'{out}-{s[1]}.png').write_bytes(pic.png())
            elif k=='windows': r=len(disp.places() or [])
            elif k=='find':
                g=subprocess.run(['grep','-rlaF','--',s[1],str(home)],capture_output=True,text=True).stdout.split('\n'); r=[x.replace(str(home),'~') for x in g if x][:8]
            did.append([s,p.poll(),r])
            if p.poll() is not None and k not in('find','quit'): break
        alive=p.poll() is None; end=p.poll()
        if alive:
            combo('cmd+q'); 
            try: end=p.wait(10)
            except subprocess.TimeoutExpired: end='killed'; os.killpg(p.pid,signal.SIGKILL); p.wait()
        report['launches'].append(dict(alive_until_quit=alive,exit=end,steps=did))
print('RESULT '+json.dumps(report))

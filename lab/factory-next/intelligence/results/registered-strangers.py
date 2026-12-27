"""The test registered on 26 Dec before any of these recordings was looked at: do decides.py's suspects, named without macOS's recording of the app, hit wrong answers?
One app after the other: unpack, name, judge by macOS, delete again. A line of JSON for each app."""
import sys,glob,collections,json,os,shutil,subprocess
D="/srv/work/intel/lab/"; sys.path[:0]=[D+"factory-next/intelligence",D+"seam",D+"farm"]; sys.dont_write_bytecode=True
import decides, experiment, seam, against, functions
R="/srv/lab/farm/results/seam-v4/"; B="/srv/lab/scratch/intel/apps/"; OUT="/srv/lab/scratch/intel/registered.jsonl"
rec=experiment.recordings(); mac_run=against.genuine(); done={json.loads(l)["app"] for l in open(OUT)} if os.path.exists(OUT) else set()
def q(r,c):
    who=c.who.replace("super ",""); plus="+" if who.startswith("+") else ""; return (plus+r.public(who.lstrip("+")),c.name,tuple(c.values))
def one(a):
    f=R+a+".seam.txt.xz"; mine=not os.path.exists(B+a)
    if a not in rec or not os.path.exists(f): return {"app":a,"skipped":"no recording"}
    subprocess.run([sys.executable,"-B","/srv/lab/scratch/intel/unpack.py",a],capture_output=True)
    apps=[p for p in glob.glob(f"{B}{a}/**/*.app",recursive=True) if ".app/" not in p.split("/apps/")[1]]
    try:
        if not apps: return {"app":a,"skipped":"no app"}
        here=seam.Record(f); mac=seam.Record(rec[a]); truth=collections.defaultdict(list)
        for c in mac.calls:
            if c.kind=="m" and c.back: truth[q(mac,c)].append(c.back)
        seen={}; keyof={}
        for c in here.calls:
            if c.kind!="m" or not c.back: continue
            k=q(here,c); keyof[str(c)]=(k,c.back)
            if k in truth and decides.zero(" ".join(c.back))==0 and k not in seen: seen[k]=not any(seam.alike(c.back,b,here,mac) for b in truth[k])
        named=[]
        for score,part,text,undone,share,n in decides.suspects(apps[0],f,a):
            k,back=keyof.get(text,(None,None)); t=truth.get(k)
            named.append({"part":part,"question":text[:120],"undone":len(undone),"share":round(share,2),"apps":n,"judged":bool(t),"wrong":bool(t) and not any(seam.alike(back,b,here,mac) for b in t),"macOS":" ".join(t[0])[:60] if t else None})
        lost=[]
        if a in mac_run:
            res=functions.compare(mac_run[a],json.load(open(R+a+".json"))); 
            for l in (res[0] if isinstance(res,tuple) else res):
                if l.get("ours") and l["verdict"] not in ("same","quiet on macOS","behind another","not reached"): lost.append(l["ours"])
        return {"app":a,"named":named,"nothing":len(seen),"nothing wrong":sum(seen.values()),"lost":lost}
    except Exception as e: return {"app":a,"skipped":repr(e)[:200]}
    finally:
        if mine: shutil.rmtree(B+a,ignore_errors=True)
for a in sorted(os.path.basename(p)[:-5] for p in glob.glob(R+"*.json")):
    if a not in done:
        r=one(a); open(OUT,"a").write(json.dumps(r)+"\n"); print(a,len(r.get("named",[])),sum(x["wrong"] for x in r.get("named",[])),r.get("skipped",""),flush=True)

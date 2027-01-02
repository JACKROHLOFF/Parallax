"""names.py ROOT: did the names of the accepted repairs reach the installed libraries?"""
import sys,json; from pathlib import Path
sys.path.insert(0,'/srv/lab/Parallax'); from parallax import survey
s=survey.System.read([Path(sys.argv[1])/'libexec/darling'],'x86_64'); cs={r['id']:r for r in json.load(open('/srv/camp/cases.json'))}; ok=bad=0
for n in json.load(open('/srv/camp/out/applied-i3.json'))['done']:
    i=n.split('.')[0]
    if i not in cs: continue
    gone=[d for l,x,d in cs[i]['names'] if not s.offers(l,x)]
    if gone: bad+=1; print(n,cs[i]['lib'],cs[i]['what'],f"{len(gone)} of {len(cs[i]['names'])} not there:",gone[0][:110],'| elsewhere:',s.elsewhere(next(x for l,x,d in cs[i]['names'] if d==gone[0])))
    else: ok+=1
print(ok,'repairs with all names,',bad,'without')

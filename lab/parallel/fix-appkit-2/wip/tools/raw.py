# raw.py REGEX : every call with both answers
import sys
a=sys.argv[1]; sys.argv=["m","ZZZ"]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("/srv/work/lane/m.py").read())
import re
for n,c in cases.items():
    if re.search(a,c[0]+" "+c[1]+c[2]): 
        x,y=mac.get(n),ours.get(n); print(n,c[0],c[1]+c[2],"#"+c[3],[said(z)[:50] for z in c[4:]],"M",(x or "ends")[:W],"" if x==y else "| D "+(y or "ends")[:W])

# src.py FILE sel... : bodies of methods whose first selector part matches
import sys,re,subprocess
f=sys.argv[1]; s=open(f).read()
for sel in sys.argv[2:]:
    for m in re.finditer(r"^[-+] ?(\([^)]*\) ?)?%s\b[^;{]*\{.*?^\}"%re.escape(sel),s,re.M|re.S):
        l=s[:m.start()].count("\n")+1; t=m.group(0); print(f"--{f.split('/')[-1]}:{l}"); print(t if len(t)<2500 else t[:2500]+"…")

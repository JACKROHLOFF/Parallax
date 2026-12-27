"""weak.py ROOT APP...: as missing.py, for the optional references: the app opens without them but may lack something."""
import os,sys
s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'missing.py')).read()
s=s.replace("if not m or m[1]: continue","if not m or not m[1]: continue").replace('or deps[d]=="LOAD_WEAK"','')
exec(compile(s,'missing','exec'))

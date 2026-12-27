"""result(slug, status, text): the tester's part of a bug file, and nothing else in it"""
import re, sys, json, time
from pathlib import Path
B=Path('/srv/work/bugs/lab/bugs')
BUILD='Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors'
def result(slug,status,text,build=BUILD):
    assert status in ('confirmed','not reproduced',"can't test here",'new')
    f=B/f'{slug}.md'; s=f.read_text(); s,n=re.subn(r'(?m)^status:.*$',f'status: {status}',s,count=1); assert n==1,slug
    head,mark,tail=s.partition('\n## Test result'); assert mark,slug
    after=re.search(r'\n## ',tail); rest=tail[after.start():] if after else ''
    f.write_text(head+mark+f"\n{time.strftime('%Y-%m-%d',time.gmtime())}, **{status}**. Build: {build}.\n\n{text.strip()}\n"+rest)
def out(name, i=1, keep=r'.', drop=r'STUB: \[<', n=30):
    L=[re.sub(r'0x[0-9a-f]{9,}','0x…',l) for l in (Path('/srv/lab/bugs/t/out')/f'{name}.{i}').read_text(errors='replace').splitlines() if re.search(keep,l) and not re.search(drop,l)]
    return '```\n'+'\n'.join(L[:n])+'\n```'

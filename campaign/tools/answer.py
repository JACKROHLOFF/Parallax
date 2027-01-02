"""answer.py: a model's answer -> edits, and what reading alone can rule out"""
import re
from pathlib import Path
class Bad(Exception): pass
TRAP=re.compile(r'\b(fatalError|preconditionFailure|assertionFailure|abort|__builtin_trap|_openSwiftUI\w*(?:Unimplemented|Unreachable)\w*)\s*\(')
def norm(t): return '\n'.join(l.rstrip() for l in t.split('\n'))
def parse(text):
    text=re.sub(r'^```\w*\s*$','',text,flags=re.M); m=re.search(r'DECLINE:\s*(.*)',text)
    if m and '### FILE:' not in text: raise Bad('declined',m[1][:400])
    edits=[]
    for part in re.split(r'^#{2,4} FILE:\s*',text,flags=re.M)[1:]:
        name,_,body=part.partition('\n'); name=name.strip().strip('`*').removeprefix('./').removeprefix('/srv/fresh/src/darling/')
        bl=re.findall(r'^<{5,9} ?SEARCH[^\n]*\n(.*?)^={5,9}[^\n]*\n(.*?)^>{5,9} ?REPLACE',body,flags=re.M|re.S)
        if not bl: raise Bad('bad format',f'no edit block for {name}')
        edits.append((name,[(a,b) for a,b in bl]))
    if not edits: raise Bad('bad format','no FILE in the answer')
    return edits
def apply(edits,top):
    """Writes the edits below TOP. Gives the changed files: [(name, was it new)]"""
    out=[]
    for name,blocks in edits:
        if name.endswith(('CMakeLists.txt','.cmake')): continue   # the tools register new files themselves
        p=(top/name).resolve()
        if not p.is_relative_to(top.resolve()) or '..' in name: raise Bad('ruled out','a path outside of the source: '+name)
        if '/tests/' in '/'+name or '/test/' in '/'+name: raise Bad('ruled out','touches a test: '+name)
        new=not p.exists()
        if not new and not p.is_file(): raise Bad('bad format',name+' is a folder')
        t='' if new else p.read_text(errors='surrogateescape')
        for a,b in blocks:
            if TRAP.search(re.sub(r'//[^\n]*|/\*.*?\*/','',b,flags=re.S)) and not TRAP.search(a): raise Bad('ruled out','stops the program: '+TRAP.search(re.sub(r'//[^\n]*','',b))[0] if TRAP.search(re.sub(r'//[^\n]*','',b)) else 'stops the program')
            if not a.strip():
                if new: t=b if not t else t+'\n'+b
                else: t=t.rstrip('\n')+'\n\n'+b   # an addition at the end
                continue
            if new: raise Bad("doesn't fit",f'{name} does not exist')
            if t.count(a)==1: t=t.replace(a,b); continue
            A=norm(a).strip('\n').split('\n'); T=t.split('\n'); N=[l.strip() for l in T]; A2=[l.strip() for l in A]
            at=[i for i in range(len(T)-len(A)+1) if N[i:i+len(A)]==A2]
            if len(at)!=1:   # the same words, other spaces or line ends
                sq=lambda x: re.sub(r'\s+','',x); flat=[(i,c) for i,c in enumerate(t) if not c.isspace()]; f2=''.join(c for _,c in flat); q=sq(a)
                if len(q)>12 and f2.count(q)==1:
                    k=f2.index(q); i0=t.rfind('\n',0,flat[k][0])+1; i1=t.find('\n',flat[k+len(q)-1][0]); i1=len(t) if i1<0 else i1; t=t[:i0]+b.rstrip('\n')+t[i1:]; continue
                if name.endswith('.h') and sq(b).find(q)>=0 and len(sq(b))>len(q):   # only adds to a header: what is new goes before its end
                    old={l.strip() for l in a.split('\n')}; add='\n'.join(l for l in b.split('\n') if l.strip() not in old or not l.strip()).strip('\n')
                    e=[m.start() for m in re.finditer(r'^(#endif|NS_ASSUME_NONNULL_END|CF_ASSUME_NONNULL_END|CF_EXTERN_C_END|__END_DECLS)',t,flags=re.M)]; e=next((x for x in e if not t[x:].strip().count('@interface') and len(t)-x<400),len(t)); t=t[:e]+add+'\n\n'+t[e:]; continue
            if len(at)!=1: raise Bad("doesn't fit",f"{name}: the SEARCH text occurs {len(at) or t.count(a)} times: {A[0][:120]}")
            T[at[0]:at[0]+len(A)]=b.rstrip('\n').split('\n'); t='\n'.join(T)
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t,errors='surrogateescape'); out.append((name,new))
    return out

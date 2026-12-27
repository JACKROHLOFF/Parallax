exec(open("/srv/work/lane/causes.py").read().split("def parts")[0])
c1=collections.Counter(); meth=collections.defaultdict(set)
for n,c in cases.items():
    if ours.get(n) in("absent","no class") and mac.get(n) not in(None,"absent"):
        c1[c[0]]+=1; meth[c[0]].add(c[1]+c[2])
for k,v in c1.most_common(): 
    if MINE.match(k): print(v,len(meth[k]),k,"(no class)" if any(ours[n]=="no class" for n,c in cases.items() if c[0]==k and n in ours) else "",*sorted(meth[k])[:6])
print(sum(v for k,v in c1.items() if MINE.match(k)))

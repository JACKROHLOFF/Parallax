import json,sys
d=json.load(open(sys.argv[1]))
def t(x): return "".join(i.get("text","") or i.get("code","") or t(i.get("inlineContent",[])) for i in x)
print("#",d["metadata"].get("title"),"|",t(d.get("abstract",[])),"|",[p.get("name")+" "+str(p.get("introducedAt")) for p in d["metadata"].get("platforms",[]) if p.get("name") in("macOS",)])
for s in d.get("primaryContentSections",[]):
    if s["kind"]=="declarations":
        for x in s["declarations"]: print("  ", "".join(k["text"] for k in x["tokens"])[:400])
    if s["kind"]=="parameters":
        for x in s["parameters"]: print("   param",x["name"],":", " ".join(t(c.get("inlineContent",[])) for c in x["content"]))
    if s["kind"]=="content":
        for c in s["content"]: print("  ",c.get("type"), t(c.get("inlineContent",[])) or c.get("code") or c.get("text"))

"""rsp.py TARGET-FILE OUT: the list of what is linked, as ninja would write it, from build.ninja"""
import re, sys
lines = open("build.ninja").read().split("\n")
i = next(n for n, l in enumerate(lines) if l.startswith("build " + sys.argv[1] + ": "))
rule, inputs = re.match(r"build \S+?: (\S+) (.*)", lines[i]).groups()
given = {}
for l in lines[i + 1:]:
    if not l.startswith("  "): break
    k, v = l.strip().split(" = ", 1); given[k] = v
given["in_newline"] = "\n".join(inputs.split(" | ")[0].split(" || ")[0].split()); given["in"] = given["in_newline"].replace("\n", " ")
rules = open("CMakeFiles/rules.ninja").read()
content = re.search(r"rule " + rule + r"\n(?:  .*\n)*?  rspfile_content = (.*)\n", rules)[1]
out = re.sub(r"\$(\w+)", lambda m: given.get(m[1], ""), content).replace("$ ", " ").replace("$:", ":").replace("$$", "$")
open(sys.argv[2], "w").write(out + "\n"); print(len(out), out[-600:])

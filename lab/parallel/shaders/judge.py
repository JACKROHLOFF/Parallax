#!/usr/bin/env python3
"""judge.py MSLC OUT.tsv NAME=FOLDER...: published Metal source through Darling's shader compiler, and the causes behind what fails, the most frequent first. No Mac, no Darling, nothing installed.
A file of Dawn's holds one shader for each entry point, one after another ("//", "// NAME", "//" before each): each is judged alone, as Dawn hands them to Metal. What its authors mark as failed ("SKIP") is left out.
OUT: name, file[#entry], what the compiler said ("" = it gave SPIR-V).   TOP=n causes   ONLY=regex of files   KEEP=folder for the split shaders   VAL=spirv-val: check the code as well   CHECK=1: check it with spvcheck.py beside this (no spirv-val needed)   LIST=file of NAME, tab, FILE: only those"""
import collections, concurrent.futures, importlib.util, os, re, subprocess, sys, tempfile
from pathlib import Path

MSLC, VAL, CHECK = sys.argv[1], os.environ.get("VAL"), None
if os.environ.get("CHECK"): spec = importlib.util.spec_from_file_location("spvcheck", Path(__file__).with_name("spvcheck.py")); CHECK = importlib.util.module_from_spec(spec); spec.loader.exec_module(CHECK)
HEAD = re.compile(r"^//\n// ([\w ]+)\n//\n", re.M); WORK = tempfile.mkdtemp(prefix="judge")


def bound(text):
    """naga's tests leave the places of resources open and write [[user(fake0)]]; wgpu gives real ones. So does this, counted for each kind and entry point (naga puts each parameter on a line of its own)."""
    if "[[user(fake0)]]" not in text: return text
    out, counts = [], collections.Counter()
    for line in text.split("\n"):
        if line.endswith("("): counts.clear()
        if "[[user(fake0)]]" in line:
            kind = "sampler" if re.search(r"\bsampler\b", line) else "texture" if re.search(r"(texture|depth)(1d|2d|3d|cube|_buffer)", line) else "buffer"
            line = line.replace("[[user(fake0)]]", f"[[{kind}({counts[kind]})]]"); counts[kind] += 1
        out.append(line)
    return "\n".join(out)


def shaders(path):
    text = bound(path.read_text(errors="replace"))
    if not text.strip() or "SKIP:" in text[:300] or "Failed to generate" in text or text.startswith("### Compilation failed"): return []
    cuts = list(HEAD.finditer(text))
    if len(cuts) < 2: return [("", text)]
    return [("#" + m[1], text[:cuts[0].start()] + text[m.end():(cuts[i + 1].start() if i + 1 < len(cuts) else None)]) for i, m in enumerate(cuts)]


def said(name, path, entry, text):
    at = Path(WORK) / re.sub(r"\W+", "_", f"{name}{path}{entry}")[-180:]; source, out = at.with_suffix(".metal"), at.with_suffix(".spv"); source.write_text(text)
    try:
        try: r = subprocess.run([MSLC, "-o", str(out), str(source)], capture_output=True, text=True, timeout=20, errors="replace")
        except subprocess.TimeoutExpired: return "hangs"
        if r.returncode == 0 and VAL:
            v = subprocess.run([VAL, "--target-env", "vulkan1.2", str(out)], capture_output=True, text=True, errors="replace")
            return "" if v.returncode == 0 else "INVALID " + v.stderr.strip().split("\n")[0][:200]
        if r.returncode == 0 and CHECK and out.exists(): return "".join("WRONG " + e for e in CHECK.check(out.read_bytes())[:1])
        if r.returncode == 0: return ""
        lines = [l for l in (r.stderr + r.stdout).split("\n") if l.strip()] or [""]
        return (f"crash {-r.returncode}: " if r.returncode < 0 else "") + re.sub(r"^mslc: ", "", lines[0]).replace(str(source), "").lstrip(":0123456789 ")[:240]
    finally:
        source.unlink(missing_ok=True); out.unlink(missing_ok=True)


def one(job):
    name, root, path = job
    return [(name, f"{path.relative_to(root)}{e}", said(name, path.relative_to(root), e, t)) for e, t in shaders(path)]


def cause(s): return re.sub(r"\"[^\"]*\"|'[^']*'", "_", re.sub(r"\b\d+\b", "N", s))[:130]


def main():
    only = re.compile(os.environ.get("ONLY", "")); jobs = []; listed = os.environ.get("LIST") and {tuple(re.split(r"[\t#]", l.rstrip("\n"))[:2]) for l in open(os.environ["LIST"])}
    for a in sys.argv[3:]:
        name, root = a.split("="); root = Path(root)
        jobs += [(name, root, p) for p in sorted(root.rglob("*")) if p.is_file() and (p.suffix in (".metal", ".msl") or name == "spirv-cross") and only.search(str(p)) and (not listed or (name, str(p.relative_to(root))) in listed)]
    ok, why, first, rows = collections.Counter(), collections.defaultdict(collections.Counter), {}, []
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() * 2) as pool:
        for got in pool.map(one, jobs):
            for name, path, s in got:
                ok[name, not s] += 1; rows.append(f"{name}\t{path}\t{s}\n")
                if s: why[name][cause(s)] += 1; first.setdefault((name, cause(s)), path)
    open(sys.argv[2], "w").writelines(rows)
    for name in dict.fromkeys(j[0] for j in jobs):
        a, b = ok[name, True], ok[name, False]; print(f"{name}: {a} of {a + b} ({100 * a / max(1, a + b):.1f} %)")
        for w, n in why[name].most_common(int(os.environ.get("TOP", 12))): print(f"   {n:5} {w}   [{first[name, w][-70:]}]")


if __name__ == "__main__": main()

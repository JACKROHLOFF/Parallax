"""probes.py: the small Mac programs for the mechanisms many apps share, for both processors. Facts first, then a verdict."""
import json, os, re, subprocess, sys, threading, time
import checks as c, mac
from desktop import Case, OUT
case = Case("probes")
mac.setup()


def run(name, machine, seconds=40):
    path = mac.guest(f"/probes/{name}-{machine}")
    box, begin = {}, time.monotonic()

    def watch():
        while "end" not in box:
            for p in mac.processes():
                if any(a.endswith(f"{name}-{machine}") for a in p["argv"][:3]) and "mldr" in p["exe"]:
                    box["libraries"] = sorted({f for f in p["files"] if mac.HINTS.search(f)} | set(box.get("libraries", [])))
                    box["page size"] = p["page size"]
            time.sleep(0.05)
    job = threading.Thread(target=watch); job.start()
    try:
        got = mac.shell(path, timeout=seconds)
    except subprocess.TimeoutExpired as e:
        raise c.Wrong(f"hung for {seconds} s; it had said: {(e.stdout or b'')[-200:]!r}") from None
    finally:
        box["end"] = True; job.join()
    (OUT / f"{name}-{machine}.log").write_text(f"exit {got.returncode}\n{got.stdout}\n{got.stderr}")
    case.facts[f"{name} {machine}"] = {"exit": got.returncode, "said": got.stdout.strip()[-900:], "errors": got.stderr.strip()[-500:], "page size": box.get("page size"),
                                       "graphics and compiler libraries": box.get("libraries"), "seconds": round(time.monotonic() - begin, 1)}
    if got.returncode < 0 or got.returncode >= 128 or not got.stdout.strip():
        raise c.Wrong(f"crashed or said nothing (exit {got.returncode}): {got.stderr.strip()[-160:]}")
    return got


def spawn(m):
    d = json.loads(run("spawn", m).stdout)
    if d["zone never called"] == 200:
        raise c.Invalid("the memory zone was never called, so the original problem can't be seen")
    if bad := {k: v for k, v in d.items() if v and k not in ("rounds", "zone never called")}:
        raise c.Wrong(f"in {d['rounds']} rounds: {bad}")
    return d


def surface(m):
    got = run("surface", m)
    d = json.loads(got.stdout)
    case.facts[f"surface limits {m}"] = d["limits"]
    problems = []
    if d["public"] != {"first look": "ff112233", "after the writer changed it": "ff445566 1"}:
        problems.append(f"a public picture: {d['public']}")
    if d["private"]["first look"] != "none":
        problems.append(f"a private picture is readable by an unrelated program: {d['private']}")
    if any(v["through a float"] < 0 for k, v in d["limits"].items() if k != "bytes per row"):
        problems.append(f"a size limit turns negative: {d['limits']['width']}")
    if problems:
        raise c.Wrong("; ".join(problems))
    return d


def metal(m):
    got = run("metal", m)
    text = got.stdout
    if "device none" in text:
        raise c.Wrong("Metal finds no graphics device: " + got.stderr.strip()[-200:])
    near = lambda name, l, r: re.search(rf"{name} left {l} right {r} status 4", text)  # noqa: E731
    if not near("clear", "255,0,0", "255,0,0"):
        raise c.Wrong("clearing a picture reads back wrong: " + text.strip()[-200:])
    if not near("draw", "255,0,0", "0,255,0"):
        raise c.Wrong("drawing with shaders fails: " + text.strip()[-250:])
    return text.splitlines()[0]


try:
    for m in ("arm64", "x86_64"):
        case.step(f"{m}: new processes know who they are", lambda: spawn(m))
        case.step(f"{m}: shared pictures", lambda: surface(m))
        case.step(f"{m}: Metal draws", lambda: metal(m))
finally:
    mac.stop()
sys.exit(case.state != "PASS")

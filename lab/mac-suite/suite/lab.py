"""lab.py APP: the checkout's own lab, unchanged, inside the sandbox; its results go through the strict reader."""
import json, os, subprocess, sys, time
from pathlib import Path
import checks as c
from desktop import OUT, Case, until
app = sys.argv[1]
case = Case(f"lab-{app}")
folder = OUT / "lab"
folder.mkdir(exist_ok=True)
names = {a["id"]: a["name"] for a in json.loads(Path("/source/desktop-config/nixos/darling/lab/apps.json").read_text())["apps"]}
sound = subprocess.Popen(["pulseaudio", "-n", "--daemonize=no", "--exit-idle-time=-1", "--use-pid-file=no", "-L", "module-native-protocol-unix", "-L", "module-null-sink sink_name=first"],
                         stdout=(OUT / "pulse.log").open("w"), stderr=subprocess.STDOUT)
until("no private sound server", lambda: subprocess.run(["pactl", "info"], capture_output=True).returncode == 0, 10)
began = time.time()
job = subprocess.run([os.environ["MACLAB_LAB"] + "/bin/ourdesktop-darling-lab", os.environ["MACLAB_DARLING"], str(folder), app],
                     stdout=(OUT / "lab.log").open("w"), stderr=subprocess.STDOUT)
case.facts |= {"exit": job.returncode, "asked": app}
for f in folder.glob("*.png"):
    f.rename(OUT / f.name)
try:
    case.facts["raw results"] = json.loads((folder / "results.json").read_text())
    for name, r in case.facts["raw results"].items():
        for check in r["checks"]:
            def said(check=check):
                if not check["ok"]:
                    raise c.Wrong(check.get("why", ""))
                return f"{check.get('seconds')} s"
            case.step(f"the lab says: {check['name']}", said)
except (OSError, ValueError):
    pass
case.step("the results are complete and all pass", lambda: c.lab_results(folder, [app], names, job.returncode, began))
sound.terminate()
sys.exit(case.state != "PASS")

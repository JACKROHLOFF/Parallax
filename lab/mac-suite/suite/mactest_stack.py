"""See mactest.sh, RUNNER=mactest_stack.sh: what each thread of the folder's first program does after STACK_AFTER (4) seconds."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import Desktop
desk = Desktop(); subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
program = sorted(Path(sys.argv[1]).iterdir())[0]; job = desk.start([str(mac.DARLING / "bin/darling"), "shell", mac.guest(program), *os.environ.get("TEST_ARGS", "").split()], "app.log", cwd="/", stdin=subprocess.DEVNULL); time.sleep(float(os.environ.get("STACK_AFTER", "4")))
for p in mac.processes():
    if any(program.name in a for a in p["argv"][:1]) and "mldr" in p["exe"]: print(subprocess.run(["gdb", "-q", "-batch", *(["-ex", "set tdesc filename /suite/plain-arm.xml"] if "STACK_WITH" in os.environ else []), "-p", str(p["pid"]), "-x", os.environ.get("STACK_WITH", "/suite/stacks.gdb.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=40).stdout)
mac.stop(); desk.close()

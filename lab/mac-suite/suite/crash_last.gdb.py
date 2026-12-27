# for crash.sh with LAST=1: a program that handles faults of its own (Java, .NET): every fault is given to it, and what is printed are the last ones before it ended.
import re
report = open("/suite/" + ("fault_x86.gdb.py" if __import__("platform").machine() == "x86_64" else "fault.gdb.py")).read()
last = []
for i in range(400):
    try: said = gdb.execute("continue", to_string=True)
    except gdb.error as e: last.append(f"ended: {e}"); break
    if not gdb.selected_inferior().pid: last.append("ended: " + said[-300:]); break
    try: gdb.execute("python\nimport io, contextlib\nend") if False else None
    except gdb.error: pass
    import io, contextlib
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: exec(report, {"gdb": gdb})
        except Exception as e: print("no report:", e)
    last.append(f"--- fault {i}: " + out.getvalue())
for text in last[-3:]: print(text)

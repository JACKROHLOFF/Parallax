"""Is this sandbox really apart from the owner's desktop? Prints one JSON object; exit 0 only when all of it is."""
import glob, json, os, stat, sys
facts = {}
runtime = os.environ["XDG_RUNTIME_DIR"]
facts["sandbox flag"] = os.environ.get("MACLAB_SANDBOX") == "1"
facts["no sockets in the runtime folder"] = not [p for p in glob.glob(runtime + "/**", recursive=True) if stat.S_ISSOCK(os.lstat(p).st_mode)]
facts["no display variables"] = not any(os.environ.get(k) for k in ("WAYLAND_DISPLAY", "DISPLAY", "PULSE_SERVER", "DBUS_SESSION_BUS_ADDRESS", "HYPRLAND_INSTANCE_SIGNATURE"))
names = [open(p).read().strip() for p in glob.glob("/proc/[0-9]*/comm")]
facts["only our processes are visible"] = not any(n for n in names if "ypr" in n or "pipewire" in n or "claude" in n)
facts["the owner's home is absent"] = os.listdir("/home") == ["tester"] and not os.path.exists("/home/tester/.darling")
facts["the system message bus is absent"] = not os.path.exists("/run/dbus/system_bus_socket")
facts["no X sockets"] = not glob.glob("/tmp/.X11-unix/*")
print(json.dumps({"facts": facts, "processes": sorted(set(names))}, indent=1))
sys.exit(0 if all(facts.values()) else 1)

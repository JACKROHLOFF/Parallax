"""What recordings of real apps on macOS show and the source can't give."""
import re
from kit import detector, lead


@detector("notice-never-posted", "Apps ask to be told of something that nothing in the source ever tells", learned="discovery-sleep-and-wake-never-told")
def notices(c):
    for r in c.waits["notices"]:
        # another program's private news, or iOS's: only if it was seen to come
        if not r["came on macOS in"] and (r["notification"].startswith("com.apple.") and r["apps"] < 3 or r["notification"].startswith(("AVAudioSession", "UI")) or not r["constant"] and r["apps"] < 3): continue
        yield lead(r["constant"] or r["notification"], f"asked for by {r['apps']} recorded apps, came on macOS in {r['came on macOS in']}; in the source: {r['in the source']}", apps=r["some"], count=r["apps"])


@detector("question-never-asked", "macOS calls a method of the app that nothing in the source ever sends", learned="lead-dock-menu-never-asked")
def calls(c):
    for r in c.waits["calls"]:
        # a getter with a common name is asked for by bindings, whichever class happens to declare one of that name
        if not any(d == "a protocol" or re.match(r"NS(?:Object\+AppKit|View|Window|Responder|Application|Cell|\w*Cell|Control|Document|TextView|TextField|TableView|TableRowView|OutlineView|Menu|Toolbar|ScrollView|Formatter|ViewController|WindowController|CollectionView\w*|Panel|SplitView\w*|OpenGL\w*)$", d) for d in r["declared by"]): continue
        yield lead(r["method"], f"macOS called it in {r['apps']} recorded apps ({', '.join(r['declared by'])}); {r['example']}", apps=r["some"], count=r["apps"])


@detector("fixed-answer", "A method always gives one built-in answer where macOS gave real apps another", learned="files-web-sign-in-never-opens")
def fixed(c):
    for r in c.fixed:
        if r["sure"]: yield lead(r["method"], f"returns {r['returns']}; macOS {r['macOS']}", r["where"], r["some"], count=r["apps"])


@detector("super-not-there", "An app's class hands a message on to the system's class, which has no such method: an exception", learned="lead-window-validates-items")
def supers(c):
    import alive
    asked = alive.answers([k for k in c.supers if k[1][1:] not in ("initialize", "load", "class", "alloc", "new")])  # the running classes know what macros and categories make
    if asked is None: return  # without parallel/bare this can only guess, and guessed wrong five times in six
    for (cls, name), apps in c.supers.items():
        if asked.get((cls, name)) != "lacks" or asked.get((cls, ("+" if name[0] == "-" else "-") + name[1:])) == "has": continue
        yield lead(f"{name[0]}[{cls} {name[1:]}]", "sent to super by an app's own class on macOS, answered there; no class of the source from it upwards has the method", apps=apps)

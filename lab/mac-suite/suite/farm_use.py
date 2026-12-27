"""farm_use.py: does an app that shows a window also do its work? Used by farm_look.py, with the witness (witness.m) inside the app. It knows no app, only what every Mac app promises:
what is written in a window can be read in the picture; a field takes what is typed, gives it to the pasteboard and takes it back; a kind of document that the app says it opens is opened, and
its content appears, takes a word more and has it in the file after Cmd+S; a menu item that is on does something. Each check has its proof outside of the app's own word where that is possible: the pixels and what can be read in them (read.py), the pasteboard, the file on the disk, the keys through the compositor."""
import difflib, hashlib, json, lzma, os, re, shutil, struct, time, zlib
from pathlib import Path
import numpy as np
import mac, read

WORD, MORE = "quartz42", "zebrafish"
COLOURS = [(214, 40, 57), (28, 150, 74), (30, 84, 200), (240, 190, 20)]  # four boxes that no app has by itself
# Editing is tried in a field (typing), where it has something to do. The lab's window manager (sway) can neither make windows small nor zoom them: what comes of those commands here says nothing.
LEAVE = re.compile(r"^(?:undo|redo|cut|copy|paste|pasteAsPlainText|delete|selectAll|stopSpeaking|performMiniaturize|miniaturize|miniaturizeAll|performZoom|zoom|zoomAll|terminate|hide|hideOtherApplications|unhideAllApplications|performClose|orderFrontCharacterPalette|startDictation|showHelp|arrangeInFront|makeKeyAndOrderFront|submenuAction|clearRecentDocuments):?$")
LEAVE_NAME = re.compile(r"\b(?:quit|exit|log ?out|sign ?(?:out|in)|uninstall|shut ?down|restart|relaunch|updates?|web ?site|online|feedback|donate|sponsor|buy|purchase|register|licen[cs]e|report|github|twitter|discord|support|emoji|dictation|documentation|release notes|change ?log|force|kill|erase|delete all|reset)\b", re.I)
STANDARD = {"orderFrontStandardAboutPanel:": "a window", "toggleFullScreen:": "full", "openDocument:": "a window", "runPageLayout:": "a window",
            "newDocument:": "a window", "saveDocumentAs:": "a window", "print:": "a window", "printDocument:": "a window", "orderFrontFontPanel:": "a window", "orderFrontColorPanel:": "a window"}


# ---- documents with a known content ----

def png():
    a = np.zeros((240, 320, 3), np.uint8)
    for i, c in enumerate(COLOURS):
        a[120 * (i // 2):120 * (i // 2) + 120, 160 * (i % 2):160 * (i % 2) + 160] = c
    raw = b"".join(b"\0" + row.tobytes() for row in a)
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 320, 240, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def pdf():
    draw = "".join(f"{c[0] / 255:.3f} {c[1] / 255:.3f} {c[2] / 255:.3f} rg {160 * (i % 2)} {240 - 120 * (i // 2)} 160 120 re f\n" for i, c in enumerate(COLOURS)) + f"0 g BT /F 24 Tf 20 60 Td ({WORD}) Tj ET\n"
    parts = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 320 360]/Contents 4 0 R/Resources<</Font<</F 5 0 R>>>>>>",
             f"<</Length {len(draw)}>>stream\n{draw}endstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, places = "%PDF-1.4\n", []
    for i, p in enumerate(parts):
        places.append(len(out))
        out += f"{i + 1} 0 obj\n{p}\nendobj\n"
    at = len(out)
    return (out + f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n" + "".join(f"{p:010} 00000 n \n" for p in places) + f"trailer<</Size {len(parts) + 1}/Root 1 0 R>>\nstartxref\n{at}\n%%EOF\n").encode()


BOXES = "".join(f'<rect x="{160 * (i % 2)}" y="{120 * (i // 2)}" width="160" height="120" fill="rgb{c}"/>' for i, c in enumerate(COLOURS))
TEXT = f"One line about {WORD}.\n\nAnother line, so that there is more than one.\n"
MAKE = {"png": (png, "colours"), "pdf": (pdf, "colours"), "svg": (lambda: f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240">{BOXES}<text x="20" y="60" font-size="24">{WORD}</text></svg>'.encode(), "colours"),
        "html": (lambda: ("<html><body>" + "".join(f'<div style="width:320px;height:60px;background:rgb{c}">{WORD}</div>' for c in COLOURS) + "</body></html>").encode(), "colours"),
        "rtf": (lambda: (r"{\rtf1\ansi{\fonttbl\f0 Helvetica;}\f0\fs28 One line about " + WORD + r".\par Another line.\par}").encode(), "text"),
        "md": (lambda: f"# Heading\n\n{TEXT}".encode(), "text"), "json": (lambda: json.dumps({"word": WORD, "list": [1, 2, 3]}, indent=1).encode(), "text"),
        "csv": (lambda: f"name,number\n{WORD},42\nother,7\n".encode(), "text"), "xml": (lambda: f"<?xml version=\"1.0\"?>\n<a><b>{WORD}</b></a>\n".encode(), "text"), "txt": (lambda: TEXT.encode(), "text")}
KINDS = {"public.png": "png", "public.image": "png", "com.adobe.pdf": "pdf", "public.svg-image": "svg", "public.html": "html", "public.rtf": "rtf", "net.daringfireball.markdown": "md", "public.json": "json",
         "public.comma-separated-values-text": "csv", "public.xml": "xml", "public.plain-text": "txt", "public.text": "txt", "public.data": "txt", "public.item": "txt", "public.content": "txt", "public.source-code": "txt"}
NAMES = {"markdown": "md", "htm": "html", "text": "txt", "log": "txt", "*": "txt"}


def document_kind(plist):
    """The most telling kind of document that the app says it can open and that can be made here"""
    found = set()
    for t in plist.get("CFBundleDocumentTypes") or []:
        if t.get("CFBundleTypeRole") == "None":
            continue
        for e in t.get("CFBundleTypeExtensions") or []:
            found.add(NAMES.get(str(e).lower(), str(e).lower()))
        for u in t.get("LSItemContentTypes") or []:
            found.add(KINDS.get(u))
    return next((k for k in MAKE if k in found), None)


TROUBLE = re.compile(r"could ?n[o']t|couldn’t|can ?not\b|can['’]t|\bfail(?:ed|ure)|\bunable\b|\berror\b|must quit|will (?:now )?quit|not supported|does ?n[o'’]t support|not support\b|damaged|corrupt|crashed|unexpected|missing|not found", re.I)
LEAVES = re.compile(r"quit|exit|install|authori[sz]e|\bmove\b|update|upgrade|delete|remove|erase|buy|purchase|restart|relaunch|reset|open\b.*(?:log|settings|preferences|web|page)|download|sign|log ?in|register|turn on|enable|send", re.I)
GOES_ON = [re.compile(w, re.I) for w in (r"^(?:not now|later|maybe later|remind me later|no\b|don['’]t|skip|never)", r"^(?:continue|ok|okay|got it|i understand|close|done|dismiss|yes|agree|accept)\b", r"^cancel", r".")]


def labels(words):
    """Words that stand together on a line, as a person reads the name of a button: [[text, x, y, width, height]]"""
    lines, out = {}, []
    for w in words:
        lines.setdefault(w["line"], []).append(w)
    for some in lines.values():
        now = None
        for w in sorted(some, key=lambda w: w["at"][0]):
            x, y, ww, h = w["at"]
            if now and x - now[1] - now[3] < 0.9 * max(h, now[4]):
                now[0], now[2], now[3], now[4] = f"{now[0]} {w['text']}", min(now[2], y), x + ww - now[1], max(now[4], h)
            else:
                now = [w["text"], x, y, ww, h]
                out.append(now)
    return out


GO_ON = re.compile(r"(?:continue|next|get started|start|begin|skip|done|ok(?:ay)?|got it|not now|later|maybe later|close|cancel|finish|i? ?agree|accept|let.?s (?:go|start)|no,? thanks|dismiss)$", re.I)


def alike(a, b):
    """How much two texts that were read off a picture are the same, 0 to 1"""
    a, b = read.plain(a), read.plain(b)
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


# ---- the checks ----

class Use:
    def __init__(self, desk, job, name, plist):
        self.desk, self.job, self.name, self.plist, self.n = desk, job, name, plist, 0
        self.folder = Path(f"/tmp/witness-{name}")  # not in the Mac's own folder: what is put there from outside later on, a running app doesn't see
        self.said = {"steps": []}
        self.path = None  # the labels that were clicked on a genuine macOS, in order (by_eye); without it a way is found here
        self.road = None  # the names of what was tried in this app on macOS: these come first
        self.only = None  # only these functions are tried, by their names in explored.jsonl, and nothing else
        self.restart = None  # starts the app again with a fresh witness; the one who started it sets this

    @staticmethod
    def environment(name, plist):
        """What the app has to be started with, after the witness and a document that it can open were laid down"""
        folder = Path(f"/tmp/witness-{name}")
        folder.mkdir(parents=True, exist_ok=True)
        if kind := document_kind(plist):
            file = mac.PREFIX / f"private/var/tmp/work-{name}/sample {WORD[-2:]}.{kind}"
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(MAKE[kind][0]())
        ride = [n for n in ("touched", "witness") if Path(f"/probes/{n}.dylib").exists()]  # touched.c writes down every method that the app uses
        if os.environ.get("SEAM") and Path("/probes/seam.dylib").exists():
            ride = ["witness", "seam"]  # every answer that the system gives the app (lab/seam), function by function
        if os.environ.get("ATLAS") and Path("/probes/atlas.dylib").exists():
            ride = ["witness", "atlas"]  # which methods of the system each function comes through (touched.c)
        swap = f"/probes/swap/{os.environ.get('SWAP', '')}"
        if os.environ.get("SWAP") and Path(swap).exists():
            ride.append("swap")  # other behaviour for single methods (swap.m)
        for n in ride:
            other = os.environ.get("WITNESS_AS")  # a new witness on trial (LAB/probes/NAME.dylib) while other runs go on with the old one
            shutil.copy(f"/probes/{other if other and n == 'witness' else n}.dylib", folder / f"{n}.dylib")
        (folder / "touched").mkdir(exist_ok=True)
        if Path("/probes/hollow.txt").exists():
            shutil.copy("/probes/hollow.txt", folder)
        at, taught = f"/Volumes/SystemRoot/tmp/witness-{name}", []
        if os.environ.get("TEACH") and Path(f"/probes/teach/{name}.txt").exists():  # what macOS answered this app (farm.py, TEACH=1); TEACH=compare: only written down, the app keeps what it got
            taught = [f"SEAM_TEACH=/Volumes/SystemRoot/probes/teach/{name}.txt"] + (["SEAM_FORCE=0"] if os.environ["TEACH"] == "compare" else []) + ([f"SEAM_PLAN=/Volumes/SystemRoot/probes/teach/{name}.plan"] if Path(f"/probes/teach/{name}.plan").exists() else [])
        return [f"DYLD_INSERT_LIBRARIES={':'.join(f'{at}/{n}.dylib' for n in ride)}", f"WITNESS={at}", f"TOUCHED={at}/touched", "JAVA_TOOL_OPTIONS=-XX:+ErrorFileToStderr"] + ([f"SWAP=/Volumes/SystemRoot{swap}"] if "swap" in ride else []) + ([f"SEAM={at}/seam.txt", f"SEAM_MOST={os.environ['SEAM']}", f"SEAM_FUNCTIONS=/Volumes/SystemRoot/probes/seam-functions.tsv"] + taught if "seam" in ride else [])

    @staticmethod
    def used(name, to):
        """Every method that the app's processes used, each once, into one file"""
        if os.environ.get("ATLAS"):  # in order, function by function, each process by itself
            to.write_bytes(lzma.compress(b"".join(b"F " + f.name.encode() + b"\n" + f.read_bytes().rstrip(b"\0") for f in sorted(Path(f"/tmp/witness-{name}/touched").glob("*"))), preset=1))
            return -1
        some = set()
        for f in Path(f"/tmp/witness-{name}/touched").glob("*"):
            some |= {x for x in f.read_bytes().rstrip(b"\0").split(b"\n") if x[:1] in (b"+", b"-")}
        if some:
            to.write_bytes(lzma.compress(b"\n".join(sorted(some)), preset=3))
        return len(some)

    def ask(self, what, wait=6.0):
        """The witness's answer; None if it doesn't come in time (a panel holds the call, or the app hangs)"""
        self.n += 1
        half = self.folder / f"{self.n}.half"
        half.write_text(what)
        half.rename(self.folder / f"{self.n}.ask")
        self.said["steps"].append(f"{self.n} {what}")
        back, end = self.folder / f"{self.n}.json", time.monotonic() + wait
        while time.monotonic() < end and self.job.poll() is None:
            if back.exists():
                try:
                    said = json.loads(back.read_text())
                except ValueError:
                    return None
                if what in ("tree", "menus", "state") and isinstance(said, dict) and (said.get("exception") or said.get("trouble")):
                    self.said.setdefault("witness in trouble", []).append(f"{what}: {said}"[:300])
                    return None
                return said
            time.sleep(0.03)
        return None

    def screen(self):
        return np.asarray(self.desk.picture()[0])[..., :3].astype(np.int16)

    @staticmethod
    def signature(tree):
        return hashlib.md5(json.dumps([[w["title"], w["at"], w["small"], w["full"], w["sheet"], [[e.get("kind"), e.get("text"), e.get("on"), e.get("rows")] for e in w["in"]]] for w in (tree or {}).get("windows", [])]).encode()).hexdigest()

    def drawn(self, tree):
        """Of each text that the front window holds: is there anything in the picture at its place, and can its words be read there?"""
        shown = self.desk.windows()
        fronts = [w for w in tree["windows"] if w["key"] or w["main"]] or tree["windows"][:1]
        texts, undrawn, cut, tables, pictures, asked, unread, seen = 0, [], [], [], [0, 0], 0, [], []
        for w in fronts[:1]:
            real = min((s for s in shown), key=lambda s: abs(s["area"][2] - w["at"][2]) + abs(s["area"][3] - w["at"][3]) + 50 * (s["title"] != w["title"]), default=None)
            if not real or abs(real["area"][2] - w["at"][2]) > 4 or abs(real["area"][3] - w["at"][3]) > 40:
                self.said["place"] = f"window {w['at']} is shown as {real and real['area']}"
                continue
            try:
                a = np.asarray(self.desk.picture(real["area"])[0])[..., :3].astype(np.int16)
            except Exception as e:
                self.said["place"] = str(e)[:100]
                continue
            down = real["area"][3] - w["at"][3]  # a bar that the desktop adds
            seen = read.words(a)
            for e in w["in"]:
                if e.get("kind") == "table" and e["rows"] and not e["shown"]:
                    tables.append(f"{e['class']} with {e['rows']} rows")
                if e.get("kind") == "picture":
                    pictures[0] += 1
                    pictures[1] += not e.get("picture")
                if not (e.get("text") or "").strip() or e.get("kind") == "textview" and not e.get("length"):
                    continue
                x, y, ww, hh = e["at"][0] - w["at"][0], e["at"][1] - w["at"][1] + down, e["at"][2], e["at"][3]
                part = a[max(y, 0):max(y + hh, 0), max(x, 0):max(x + ww, 0)]
                if part.shape[0] < 5 or part.shape[1] < 5:
                    continue
                texts += 1
                if (part.reshape(-1, 3).max(0) - part.reshape(-1, 3).min(0)).max() < 24:
                    undrawn.append(f"{e['class']}: {e['text'][:40]}")
                elif len(read.plain(e["text"])) >= 4 and hh >= 10 and re.search(r"[A-Za-z]{3}", e["text"]):
                    # The start is enough: a long text may go on outside of the part that is in sight.
                    asked += 1
                    if read.see(e["text"][:30], read.within(seen, (x, y, ww, hh))) < 0.5:
                        unread.append(f"{e['class']}: {e['text'][:40]}")
                if e.get("wants") and e["wants"] > ww + 3 and ww > 8:
                    cut.append(f"{e['text'][:40]} ({ww} of {e['wants']})")
        self.said["texts"] = {"count": texts, "undrawn": undrawn[:12], "read": asked - len(unread), "to read": asked, "unread": unread[:12], "words in the picture": len(seen), "cut": cut[:12], "tables without rows": tables, "pictures": pictures[0], "without a picture": pictures[1]}

    def typing(self, tree):
        """A click into a field, keys through the compositor, then: does the field have the word, does the pasteboard after Cmd+C, is it gone after Cmd+Z?"""
        w = next((w for w in tree["windows"] if w["key"]), None)
        field = next((e for e in (w or {"in": []})["in"] if e.get("editable") and e.get("on", True) and e["at"][2] > 20 and e["at"][3] > 8), None)
        if not field:
            return
        real = min(self.desk.windows(), key=lambda s: abs(s["area"][2] - w["at"][2]) + abs(s["area"][3] - w["at"][3]), default=None)
        if not real:
            return
        x = real["area"][0] + field["at"][0] - w["at"][0] + min(field["at"][2] / 2, 60)
        y = real["area"][1] + field["at"][1] - w["at"][1] + min(field["at"][3] / 2, 40) + real["area"][3] - w["at"][3]
        self.desk.do(f"move {round(x)} {round(y)}", "sleep 60", "click", "sleep 120", f"type {WORD}")
        time.sleep(0.8)
        has = lambda t: any(WORD in (e.get("text") or "") for win in (t or {"windows": []})["windows"] for e in win["in"]) or any(WORD in (win.get("first text") or "") for win in (t or {"windows": []})["windows"])
        out = {"field": field["class"], "arrives": has(self.ask("tree"))}
        if out["arrives"]:
            self.desk.do("key cmd+a", "sleep 80", "key cmd+c")
            time.sleep(0.4)
            out["copied"] = WORD in ((self.ask("state") or {}).get("copied") or "")
            self.desk.do("key cmd+z")
            time.sleep(0.4)
            out["taken back"] = not has(self.ask("tree"))
        self.said["typing"] = out

    def document(self):
        kind = document_kind(self.plist)
        if not kind:
            return
        make, proof = MAKE[kind]
        source = make().decode(errors="ignore") if kind not in ("png", "pdf", "rtf") else TEXT if kind == "rtf" else WORD if kind == "pdf" else ""
        file = mac.PREFIX / f"private/var/tmp/work-{self.name}/sample {WORD[-2:]}.{kind}"
        before = self.ask("tree") or {"windows": []}
        if any("OpenPanel" in w["class"] for w in before["windows"]):  # some editors begin with it; a person would close it before opening something in the Finder
            self.desk.do("key esc")
            time.sleep(0.6)
            before = self.ask("tree") or {"windows": []}
        had = {w["number"] for w in before["windows"]}
        was, picture = self.signature(before), self.screen()
        could = read.words(picture)
        answered = self.ask(f"open /private/var/tmp/work-{self.name}/{file.name}", 8)
        out = {"kind": kind, "result": "nothing happened"}
        for _ in range(8):
            time.sleep(0.5)
            tree = self.ask("tree")
            if not tree:
                out["result"] = "no answer"
                continue
            words = " ".join([w["title"] for w in tree["windows"]] + [e.get("text") or "" for w in tree["windows"] for e in w["in"]])
            fresh = [w for w in tree["windows"] if w["number"] not in had]
            refused = next((e["text"] for w in fresh for e in w["in"] if re.search(r"(?:could ?n.t|cannot|can.t|unable|failed|error|not be opened)", e.get("text") or "", re.I)), None)
            a = self.screen()
            if (np.abs(a - picture).max(-1) > 20).mean() > 0.0004:
                picture = a
                part, words_asked = read.share(source, read.words(a), could)  # who draws the text doesn't matter: an editor of its own shows the source of a picture or a page
                if words_asked and part >= 0.5:
                    out.update({"result": "shown", "read": round(part, 2)})
                    break
            if proof == "colours":
                share = [float((np.abs(a - np.array(c)).max(-1) < 45).mean()) for c in COLOURS]
                if min(share) > 0.002:
                    out["result"] = "shown"
                    break
            elif WORD in words:
                out["result"] = "shown"
                break
            if refused:
                out["result"] = f"refused: {refused[:120]}"
            elif file.stem in words or file.name in words:
                out["result"] = "a window with its name, its content not seen"
            elif self.signature(tree) != was:
                out["result"] = "something changed, its content not seen"
        if answered and answered.get("exception"):
            out["exception"] = answered["exception"]
        self.desk.photo(f"results/{self.name}-document")
        if out["result"] == "shown" and "read" in out:
            self.edit(out, file, source, could)
        self.said["document"] = out

    def edit(self, out, file, source, could):
        """Into the document that can be read: a word more at the place of its first word, then Cmd+S. Is it to be read, and is it in the file? Viewers do neither, and that is no fault of theirs."""
        found = read.words(self.screen())
        plain, was = read.plain(source), read.plain("".join(w["text"] for w in could))
        # Of the document, not of a menu that happens to have the same name: it wasn't there before, and it lies in a line with more of the document.
        mine = [w for w in found if len(read.plain(w["text"])) >= 4 and read.plain(w["text"])[:8] in plain and read.plain(w["text"])[:8] not in was and read.plain(w["text"]) not in read.plain(file.name)]
        first = next((w for w in mine if len(mine) > 1), None)
        if not first:
            return
        x, y, w, h = first["at"]
        old = file.read_bytes()
        # The "i" makes Vim and its kind take text; for all others it's one letter more.
        self.desk.do(f"move {x + w // 2} {y + h // 2}", "sleep 60", "click", "sleep 150", f"type i{MORE}")
        time.sleep(0.8)
        seen = read.see(MORE, read.words(self.screen())) > 0.7
        self.desk.photo(f"results/{self.name}-edited")
        # The file is asked in any case: a word in the middle of a link or of coloured text is there and can't be read in the picture (TextMate, round c84a-4).
        self.desk.do("key cmd+s")
        for _ in range(12):
            time.sleep(0.25)
            if MORE.encode() in file.read_bytes():
                break
        now = file.read_bytes()
        saved = MORE.encode() in now
        out["takes a word"] = seen or saved
        if seen or saved:
            out["saves it"] = saved
        elif now != old:
            out["changed otherwise"] = True
        if not saved:
            self.desk.do("key esc")  # a viewer may have asked where to save
            time.sleep(0.3)

    def web(self, when):
        """What the app's web views say of themselves. Of many apps they are the whole content, and the app says nothing when its page stays white: here it's told whether the page came, what its scripts met, and whether the text that it has can be seen on the screen."""
        views = self.ask("web", 5)
        if not views:
            return
        seen = None
        for v in views:
            words = re.findall(r"[A-Za-z]{4,}", v.get("text") or "")[:40]
            if words and not v.get("hidden"):
                seen = seen or read.words(self.screen())
                v["read"] = round(read.share(" ".join(words), seen, [])[0], 2)
        self.said.setdefault("web", {})[when] = views

    def status(self):
        """The app's items in the menu bar. An app that lives there does so by them: each has to show something, and to answer a click with a menu that isn't empty, a window or a popover."""
        items = (self.ask("status") or {}).get("items", [])
        if not items:
            return
        out = {"items": len(items), "shows nothing": 0, "answers": 0, "silent": []}
        for n, item in enumerate(items):
            if not item["visible"]:
                out["items"] -= 1
                continue
            if not (item["title"].strip() or min(item["picture"]) > 1 or item["view"]):
                out["shows nothing"] += 1
            if item["menu"]:
                out["answers"] += 1
            elif item["action"]:
                was, picture = self.signature(self.ask("tree")), self.screen()
                self.ask("start")
                back = self.ask(f"press s{n}", 2.5)
                time.sleep(1)
                changed = self.signature(self.ask("tree", 4)) != was or float((np.abs(self.screen() - picture).max(-1) > 20).mean()) > 0.0004
                self.desk.photo(f"results/{self.name}-status")
                if back and back.get("exception"):
                    out.setdefault("exceptions", []).append(f"status item [{item['action']}]: {back['exception'][:160]}")
                out["answers"] += changed
                if not changed:
                    out["silent"].append(item["action"])
                self.ask("settle", 3)
            elif not item["view"]:
                out["silent"].append("neither a menu nor an action")
        self.said["status"] = out

    def commands(self, most, seconds):
        """Each menu item that is on, once: what changed? Nothing at all is a silent one."""
        items = self.ask("menus") or []
        self.said["menus"] = {"items": len(items), "on": sum(i["on"] for i in items)}
        todo = [i for i in items if i["on"] and i["action"] and not LEAVE.match(i["action"]) and not LEAVE_NAME.search(i["name"])]
        todo.sort(key=lambda i: (i["action"] not in STANDARD, items.index(i)))
        standard, own = [i for i in todo if i["action"] in STANDARD], [i for i in todo if i["action"] not in STANDARD]
        own = own[::max(1, len(own) // max(1, most - len(standard)))]  # spread over all menus
        end, out = time.monotonic() + seconds, {"tried": 0, "answered": 0, "did": {}, "silent": [], "wrong": [], "exceptions": [], "ended by": None}
        self.ask("start")
        for i in (standard + own)[:most]:
            if time.monotonic() > end or self.job.poll() is not None:
                break
            was, state, picture = self.ask("tree"), self.ask("state") or {}, self.screen()
            if not was:
                out["wrong"].append("the app stopped answering")
                break
            back = self.ask("press " + i["path"], 2.5)
            time.sleep(0.35)
            now, after = self.ask("tree", 4), self.ask("state", 4) or {}
            out["tried"] += 1
            if self.job.poll() is not None:
                out["ended by"] = f"{i['name']} [{i['action']}]: {self.job.returncode}"
                break
            if back and back.get("exception"):
                out["exceptions"].append(f"{i['name']} [{i['action']}]: {back['exception'][:160]}")
            changed = [k for k in ("undo", "undo name", "pasteboard", "modal", "settings", "menus") if state.get(k) != after.get(k)]
            changed += ["windows"] * (self.signature(now) != self.signature(was)) + ["screen"] * (float((np.abs(self.screen() - picture).max(-1) > 20).mean()) > 0.0004)
            want = STANDARD.get(i["action"])
            if want and now:
                had = {w["number"]: w for w in was["windows"]}
                got = {"a window": any(w["number"] not in had for w in now["windows"]), "full": any(w["full"] for w in now["windows"])}[want]
                if not got:
                    out["wrong"].append(f"{i['name']} [{i['action']}]: not {want}")
            if changed:
                out["answered"] += 1
                out["did"][f"{i['name']} [{i['action']}]"] = changed
            else:
                out["silent"].append(f"{i['name']} [{i['action']}]")
            self.ask("settle", 3)
            time.sleep(0.15)
        self.said["commands"] = out

    def explore(self, most=int(os.environ.get("EXPLORE_MOST", "120")), seconds=float(os.environ.get("EXPLORE_SECONDS", "40")), only=None):
        """Every function of the app once, from inside (explore.h). If the app ends or hangs in one, it is started again and goes on behind it, up to three times: one bad function doesn't hide the others."""
        file, lines, done, times, end = self.folder / "explored.jsonl", [], [], 0, time.monotonic() + 2.2 * seconds + 30
        getattr(self.desk, "clear", lambda: None)()
        out = {"functions": [], "ended by": [], "starts": 1}
        while True:
            file.unlink(missing_ok=True)
            leave = "|".join([LEAVE.pattern.replace("terminate|", ""), "^(?:_handleInsertFrom|startDictation|orderFrontCharacterPalette|_zoom[A-Z]|_tile[A-Z]|_moveToDisplay|alternateArrangeInFront)"])  # nothing leaves the app while it is explored, so only what a desktop does with windows stays out
            (self.folder / "explore.json").write_text(json.dumps({"leave": leave, "leave name": r"\b(?:uninstall|shut ?down|restart|relaunch|emoji)\b", "most": most, "seconds": seconds, "done": done, **({"only": only} if only else {}), **({"by hand": True} if os.environ.get("BY_HAND") else {}), **({"road": self.road} if self.road else {}), **({"undo": True} if os.environ.get("EXPLORE_UNDO") else {})}))
            self.ask("explore explore.json", 8)
            last, still = 0, time.monotonic()
            while self.job.poll() is None and time.monotonic() < end:
                time.sleep(0.15)
                size = file.stat().st_size if file.exists() else 0
                if size != last:
                    last, still = size, time.monotonic()
                    if b'{"end":' in file.read_bytes()[-400:]:
                        break
                elif time.monotonic() - still > 25:
                    break
            lines, began = [], None
            for line in file.read_text(errors="replace").splitlines() if file.exists() else []:
                try:
                    lines.append(json.loads(line))
                except ValueError:
                    pass
            for l in lines:
                if "menus" in l:
                    out["menus"], out["windows"] = l["menus"], l["windows"]
                elif "settings seen" in l:
                    out["settings seen"] = l["settings seen"]
                elif "begin" in l:
                    began = l["begin"]
                elif "name" in l:
                    began = None if l["name"] == began else began
                    out["functions"].append(l)
                elif "end" in l:
                    out["end"] = l["end"]
            done = [f["name"] for f in out["functions"]]
            gone = self.job.poll() is not None
            if began and began not in done:
                out["functions"].append({"name": began, "ended": self.job.returncode} if gone else {"name": began, "held": "the app doesn't answer any more"})
                out["ended by"].append(began)
                done.append(began)
            most, seconds = most - len(lines) // 2, min(seconds, end - time.monotonic() - 12)
            if not gone and out.get("end") not in ("held", "the app doesn't answer") and not (began and not gone):
                break
            if times >= 3 or seconds < 6 or most < 4 or not self.restart or not self.restart(self):
                break
            times += 1
            out["starts"] += 1
        self.said["explored"] = out
        menus = [f for f in out["functions"] if f.get("how") == "menu" and " / " not in f["name"]]
        short = lambda f: f["name"].removeprefix("menu ")
        self.said["menus"] = {"items": len(out.get("menus", [])), "on": sum(bool(m["on"]) for m in out.get("menus", []))}
        self.said["commands"] = {"tried": len(menus), "answered": sum(bool(f.get("did")) for f in menus), "did": {short(f): sorted({d[0] for d in f["did"]}) for f in menus if f.get("did")}, "silent": [short(f) for f in menus if not f.get("did") and not f.get("held")],
                                 "wrong": [f"{short(f)}: hangs" for f in menus if f.get("held")], "exceptions": [f"{short(f)}: {f['exception'][:160]}" for f in menus if f.get("exception")], "ended by": out["ended by"][0].removeprefix("menu ") + f": {self.job.returncode}" if out["ended by"] else None}

    def messages(self):
        """The alerts of the start, answered as a person who only wants to go on: "Not Now" before "Continue", and never what installs, moves, deletes or quits. What says that the app can't work stays as it is. Five of
        ten apps that showed nothing but such a question had counted as working, and nothing behind it was ever looked at (26 December)."""
        told = []
        for _ in range(4):
            m = self.ask("message", 4)
            if not m or not m.get("buttons"):
                break
            told.append(m)
            if TROUBLE.search(m["text"] + " " + m["more"]):
                m["left"] = "it says that something doesn't work"
                break
            fine = [b for b in m["buttons"] if b and not LEAVES.search(b)]
            choice = next((b for way in GOES_ON for b in fine if way.search(b)), None)
            if not choice:
                m["left"] = "no harmless answer"
                break
            m["answer"] = choice
            self.ask("reply " + choice, 4)
            time.sleep(1.5)
            if self.job.poll() is not None:
                break
        if told:
            self.said["messages"] = told
        return told

    def past_splash(self, tree, longest=30):
        """The windows once the picture of the start has gone. Natron and muCommander had counted as working, or as asking something, while nothing but such a picture stood there (26 December)."""
        def only_picture(t):
            some = [w for w in t["windows"] if not w["small"] and w["at"][2] > 60 and w["at"][3] > 60]
            return bool(some) and all(w.get("bare") and not w["title"] and len(w["in"]) <= 2 for w in some)
        if not only_picture(tree):
            return tree
        begin = time.monotonic()
        while time.monotonic() - begin < longest and self.job.poll() is None:
            time.sleep(1.5)
            now = self.ask("tree", 6)
            if now and now["windows"] and not only_picture(now):
                time.sleep(1.5)
                self.said["splash"] = {"seconds": round(time.monotonic() - begin, 1)}
                self.desk.photo(f"results/{self.name}")
                return self.ask("tree", 6) or now
        self.said["splash"] = {"seconds": round(time.monotonic() - begin, 1), "left": "nothing came after it"}
        return tree

    def front(self, tree):
        """The window that a person would answer now, as the witness and as the desktop know it: a dialog that holds everything else, the sheet on the largest window, or the largest window itself"""
        shown = self.desk.windows()
        some = sorted((w for w in (tree or {"windows": []})["windows"] if not w["small"] and w["at"][2] > 60 and w["at"][3] > 40), key=lambda w: -w["at"][2] * w["at"][3])
        w = next((w for w in some if w["modal"]), None) or next((w for w in some if w["sheet"]), None)
        w = w or next((w for w in some if w["key"] and w["at"][2] * w["at"][3] > 0.25 * some[0]["at"][2] * some[0]["at"][3]), None) or (some or [None])[0]
        return w, min(shown, key=lambda s: abs(s["area"][2] - w["at"][2]) + abs(s["area"][3] - w["at"][3]), default=None) if w else None

    def by_eye(self, most=14, seconds=30):
        """What an app draws itself (SwiftUI, web pages, Qt, games) has no buttons that could be asked. So labels that can be read in the front window are clicked, one after another, and what can be read then is held against
        before: first those that lead on (a welcome page, a question), then the others in an order that their words alone decide. On a genuine macOS the way is found; elsewhere the same labels are clicked in the same order (self.path)."""
        todo, tried, out = list(self.path) if self.path is not None else None, set(), {"clicks": []}
        self.said["eye"] = out
        self.ask("stay")
        end, there, area = time.monotonic() + seconds * (1 if todo is None else 2.5), None, None
        look = lambda area: np.asarray(self.desk.picture(area)[0])[..., :3].astype(np.int16)
        clear = getattr(self.desk, "clear", lambda: None)
        while len(out["clicks"]) < most and time.monotonic() < end and self.job.poll() is None and (todo is None or todo):
            clear()
            tree = self.ask("tree", 4)
            w, real = self.front(tree)
            if not real:
                break
            if there is None or real["area"] != area:
                area = real["area"]
                there = labels(read.words(look(area)))
            if "size" not in out:
                out["size"], out["labels"] = list(area[2:]), [t[0][:60] for t in there][:90]
            controls = [e["at"] for e in w["in"] if e.get("kind") in ("button", "popup", "field", "table") or e.get("kind") == "control" and e["at"][2] * e["at"][3] < 0.2 * area[2] * area[3]]
            down = area[3] - w["at"][3]
            inside = lambda x, y: any(c[0] - w["at"][0] <= x <= c[0] - w["at"][0] + c[2] and c[1] - w["at"][1] + down <= y <= c[1] - w["at"][1] + down + c[3] for c in controls)
            if todo is None:
                some = [t for t in there if 2 <= len(read.plain(t[0])) and len(t[0]) <= 32 and len(t[0].split()) <= 4 and t[2] > 30 and read.plain(t[0]) not in tried and not inside(t[1] + t[3] / 2, t[2] + t[4] / 2)]
                some.sort(key=lambda t: (not GO_ON.match(t[0]), zlib.crc32(read.plain(t[0]).encode())))
                t = (some or [None])[0]
                if not t:
                    break
            else:
                want = todo.pop(0)
                find = lambda some: max((t for t in some if alike(want, t[0]) >= 0.75), key=lambda t: alike(want, t[0]), default=None)
                t = find(there)
                if not t:  # a second look, at every writing on whatever it stands; then at the app's other windows, for a person would see it there
                    others = sorted((s["area"] for s in self.desk.windows() if s["area"] != area and s["area"][2] > 60 and s["area"][3] > 40), key=lambda s: -s[2] * s[3])
                    for place in [area] + others[:3]:
                        if t := find(some := labels(read.words(look(place), hard=True))):
                            if place != area:
                                there, area = some, place
                            break
                if not t:
                    out["clicks"].append({"label": want, "not there": True})
                    continue
            text, x, y, ww, h = t[:5]
            tried.add(read.plain(text))
            was = look(area)
            self.desk.do(f"move {area[0] + x + ww // 2} {area[1] + y + h // 2}", "sleep 40", "click")
            stop, last = time.monotonic() + 1.6, None
            time.sleep(0.12)
            while time.monotonic() < stop:
                a = look(area)
                if last is not None and a.shape == last.shape and (np.abs(a - last).max(-1) > 20).mean() < 0.0005:
                    break
                last = a
                time.sleep(0.06)
            share = float((np.abs(a - was).max(-1) > 20).mean()) if a.shape == was.shape else 1.0
            click = {"label": text[:60], "changed": round(share, 4)}
            if went := (self.ask("went", 2) or {}).get("outside"):
                click["outside"] = went
            now = self.ask("tree", 3)
            if now and tree and (more := [v for v in now["windows"] if v["number"] not in {o["number"] for o in tree["windows"]}]):
                click["windows"] = [v["title"] for v in more]
            if now and tree and (less := [o["title"] for o in tree["windows"] if o["number"] not in {v["number"] for v in now["windows"]}]):
                click["gone"] = less
            _, real = self.front(now)
            if share > 0.004 or real and real["area"] != area:
                old, area = [t[0] for t in there], real["area"] if real else area
                there = labels(read.words(look(area)))
                new = [t[0] for t in there]
                click["+"], click["-"] = [t[:60] for t in new if t not in old][:30], [t[:60] for t in old if t not in new][:30]
            out["clicks"].append(click)
            if any("SavePanel" in v["class"] or "OpenPanel" in v["class"] for v in (now or {"windows": []})["windows"]):  # it asks for a file, in a panel that is the system's: back to the app
                click["asks for a file"], there = True, None
                self.ask("cancel", 3)
                time.sleep(0.5)
        if self.job.poll() is not None:
            out["ended"] = self.job.returncode
        self.ask("free", 2)

    def behind(self, seconds=float(os.environ.get("BEHIND_SECONDS", "20"))):
        """Last of all, and only with BEHIND=1: what macOS does behind a step that can't be taken here (a menu item that is off, a button that is missing). The step's own action is sent by hand and the way goes on (explore.h: behind), so
        that one run also shows what is wrong behind the first fault. It is kept apart, in explored["behind"]: nothing of it counts as working (parallel/behind/behind.py reads it)."""
        out = (self.said.get("explored") or {}).setdefault("behind", {"functions": []})
        if not self.road: return
        file, end = self.folder / "behind.jsonl", time.monotonic() + seconds + 15
        file.unlink(missing_ok=True)
        (self.folder / "behind.json").write_text(json.dumps({**json.loads((self.folder / "explore.json").read_text()), "done": [], "road": self.road, "most": 80, "seconds": seconds}))
        self.ask("behind behind.json", 8)
        while self.job.poll() is None and time.monotonic() < end and not (file.exists() and b'{"end":' in file.read_bytes()[-400:]): time.sleep(0.15)
        began = None
        for line in file.read_text(errors="replace").splitlines() if file.exists() else []:
            try: l = json.loads(line)
            except ValueError: continue
            if "begin" in l: began = l["begin"]
            elif "name" in l: began = None; out["functions"].append(l)
            elif "end" in l: out["end"], out["steps"] = l["end"], l.get("steps")
        if began: out["functions"].append({"name": began, "ended": self.job.returncode} if self.job.poll() is not None else {"name": began, "held": "the app doesn't answer any more"})

    def all(self, most=16, seconds=30):
        """Everything, in an order in which one check doesn't spoil the next. What the app is like then is in self.said."""
        tree = self.ask("tree", 10)
        if not tree:
            self.said["trouble"] = "the witness doesn't answer"
            return self.said
        if self.messages() and self.job.poll() is None:
            tree = self.ask("tree", 10) or tree
        if (later := self.past_splash(tree)) is not tree and self.job.poll() is None:
            tree = (self.ask("tree", 10) or later) if self.messages() else later
        self.said["tree"] = tree  # everything in the windows, to be held against the same app on a genuine macOS (farm/against.py)
        self.said["windows"] = [{"title": w["title"], "class": w["class"], "holds": len(w["in"]), "kinds": sorted({e.get("kind") or "?" for e in w["in"]})} for w in tree["windows"]]
        for name, check in (("commands", lambda: self.explore(only=self.only)),) if self.only else (("drawn", lambda: self.drawn(tree)), ("web", lambda: self.web("at first")), ("typing", lambda: self.typing(tree)), ("document", self.document), ("web after", lambda: self.web("with a document")), ("status", self.status), ("eye", self.by_eye), ("commands", self.explore if os.environ.get("EXPLORE", "1") == "1" else lambda: self.commands(most, seconds)), *((("behind", self.behind),) if os.environ.get("BEHIND") else ())):
            if self.job.poll() is not None:
                self.said["ended in"] = name
                break
            try:
                check()
            except Exception as e:
                self.said.setdefault("not checked", {})[name] = f"{type(e).__name__}: {e}"[:200]
        self.said["state"] = self.ask("state", 3) if self.job.poll() is None else None
        return self.said

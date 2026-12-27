"""How a detector is written: one file in detect/detectors with

    @detector("name", "the kind of fault in a sentence", learned="slug of the bug that taught it", kinds="methods")
    def find(c):            # c.src (source.Source), c.use (source.Use), c.waits / c.fixed / c.supers (from the recordings)
        yield lead("-[Class selector:]", "what a reader should look at", place="src/...:12", apps={...})

Nothing else is needed: loop.py finds the file, runs it, measures it by the verdicts and files what is new."""
import collections, re

ALL = {}


def detector(name, about, learned="", least=1):
    def keep(f): ALL[name] = dict(name=name, about=about, learned=learned, least=least, find=f, file=f.__code__.co_filename.rsplit("/", 1)[1]); return f
    return keep


def lead(key, what, place="", apps=(), **more): return dict(key=key, what=what, place=place, apps=sorted(apps), **more)


def title(m): return f"{m.name[0]}[{m.cls} {m.name[1:]}]"


def place(x): return f"{x.path}:{x.line}"


LOGS = r"(?:NSLog|CFLog|printf|fprintf|os_log\w*|syslog|perror|puts|asl_log|STUB\w*|\w*_STUB|\w*[lL]og\w*|NSUnimplementedMethod|NSUnsupportedMethod|verbose|LOG|TRACE|CFShow|LOGF|stub|kprintf)"
LOG = re.compile(r"\b" + LOGS + r"\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\s*;")
VOID = re.compile(r"\(\s*void\s*\)\s*\w+\s*;")


def bare(body):
    """The body without its log lines and (void)x; nothing left: it does nothing"""
    return re.sub(r"\s+", " ", VOID.sub(" ", LOG.sub(" ", body))).strip()


def names(name, body): return bool(name) and re.search(rf"\b{re.escape(name)}\b", body) is not None

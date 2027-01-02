"""The rules of NSUndoManager on macOS 27.3.1. In short:

An undo manager that groups by event opens a group by itself for the first action, and asks the run loop once to close it. A group that was closed
inside another is undone with it, in its place. The name of an action, and whether it can be thrown away, belong to the outermost group. What an
action registers while it is undone makes a group on the other side. Any new action ends what could be redone, even one that is refused because no
group is open. Undoing nothing is no error; undoing with groups open is one.
"""


class Refused(Exception):
    """macOS raises NSInternalInconsistencyException."""


class Group:
    def __init__(self):
        self.actions, self.name, self.discardable = [], "", False


def actions_of(items):
    """In the order in which they are undone."""
    for item in reversed(items):
        if isinstance(item, list):
            yield from actions_of(item)
        else:
            yield item


def without_targets(items):
    items[:] = [item for item in items if isinstance(item, list) and not (item and not without_targets(item))]
    return items


class Model:
    def __init__(self, start):
        words = start[0].split()
        self.by_event, self.levels = words[1] == "event1", int(words[2][len("levels"):])
        self.done, self.undone = [], []  # what can be undone, and redone
        self.open, self.path = None, []  # the outermost open group, and the lists of the open groups from the outside in
        self.asked = False  # the run loop was asked to close the group of the event
        self.state, self.other, self.before = "", None, None
        self.things, self.told = [], []
        self.number = 1  # of the next thing

    # -- what the manager does

    def tell(self, what):
        self.told.append(what)

    def open_group(self):
        if not (self.by_event and not self.path):
            self.tell("c")
        if self.path:
            inner = []
            self.path[-1].append(inner)
            self.path.append(inner)
        else:
            self.open = Group()
            self.path = [self.open.actions]
        self.tell("DidOpenUndoGroup")

    def begin(self):
        if self.by_event and not self.path and not self.asked:
            self.asked = True
            self.open_group()
        self.open_group()

    def end(self):
        self.tell("c")
        if not self.path:
            raise Refused
        self.tell("WillCloseUndoGroup")
        mark = "{1}" if self.open.discardable else ""
        if not self.path.pop():
            self.undone.clear()
        if not self.path:
            self.push(self.done, self.open)
            self.open = None
        self.tell("DidCloseUndoGroup" + mark)

    def push(self, side, group):
        side.append(group)
        while self.levels and len(side) > self.levels:
            side.pop(0)

    def need_group(self):
        if not self.path:
            if not self.by_event or self.asked:
                raise Refused
            self.asked = True
            self.open_group()

    def register(self, action):
        if self.state:
            self.other.actions.append(action)
            return
        self.undone.clear()
        self.need_group()
        self.path[-1].append(action)

    def undo(self):
        self.tell("c")
        if len(self.path) == 1 and self.asked:
            self.end()
            self.asked = False
        if self.path:
            raise Refused
        self.undo_nested()

    def undo_nested(self):
        self.tell("c")
        if self.path:
            inner = self.path[-1]
            if not (inner and isinstance(inner[-1], list)):
                raise Refused
            group = Group()
            group.actions, group.name, group.discardable = inner.pop(), self.open.name, self.open.discardable
            self.run(group, "u")
        elif self.done:
            self.run(self.done.pop(), "u")

    def redo(self):
        self.tell("c")
        if self.undone:
            self.run(self.undone.pop(), "r")

    def run(self, group, way):
        undoing = way == "u"
        self.tell("WillUndoChange" if undoing else "WillRedoChange")
        self.state, self.before, self.other = way, group, Group()
        self.other.name, self.other.discardable = group.name, group.discardable
        level = 1 if undoing else len(self.path) + 1
        if not (self.by_event and level == 1):
            self.tell("c")
        self.level = level
        for action in actions_of(group.actions):
            action()
        self.tell("c")
        if not undoing:
            self.tell("c")
        if not undoing and self.path:
            self.path[-1].append(self.other.actions)
            self.open.name, self.open.discardable = self.other.name, self.other.discardable
        elif self.other.actions:
            self.push(self.undone if undoing else self.done, self.other)
        self.state = ""
        self.tell(("DidUndoChange" if undoing else "DidRedoChange") + ("{1}" if group.discardable else ""))

    def name(self, what):
        if self.state:
            self.other.name = what
            return
        self.need_group()
        self.open.name = what

    # -- what the probe has it do

    def add(self, thing):
        if self.state:
            self.tell(f"{self.state}+{thing}")
        self.things.append(thing)
        self.register(lambda: self.drop(thing))

    def drop(self, thing):
        if self.state:
            self.tell(f"{self.state}-{thing}")
        if self.things:
            self.things.pop()
        self.register(lambda: self.add(thing))

    def set(self, thing, name):
        old = self.things[-1] if self.things else None
        self.register(lambda: self.set(old, name))
        if self.things:
            self.things.pop()
        if thing is not None:
            self.things.append(thing)
        self.name(name)

    def block(self, thing):
        self.tell(f"b{thing}")
        self.things.append(thing)

    def multi(self, thing):
        """An action that opens a group of its own, also while it is undone."""
        seen = f"{self.state}*{thing}"
        if not self.state:
            self.tell(seen)
            self.begin()
            self.add(thing)
            self.name("Multi")
            self.register(lambda: self.multi(thing))
            self.end()
            return
        self.tell(f"{seen}[l{self.level} 1 '{self.before.name}' '{self.other.name}']")
        self.tell(f"c[l{self.level + 1}]")
        outer, inner = self.other.actions, []
        outer.append(inner)
        self.other.actions = inner
        self.add(thing)
        self.other.name = "Multi"
        self.register(lambda: self.multi(thing))
        self.other.actions = outer
        self.tell(f"c[l{self.level} '{self.before.name}' '{self.other.name}']")

    def step(self, did):
        words = did.split(" ")
        what, self.told = words[0], []
        try:
            if what in ("add", "block", "multi"):
                thing = self.number = int(words[1])
                self.number += 1
                self.register(lambda: self.block(thing)) if what == "block" else getattr(self, what)(thing)
            elif what == "set":
                self.number = int(words[1]) + 1
                self.set(int(words[1]), words[2] if len(words) > 2 else "")
            elif what == "name":
                self.name(words[1] if len(words) > 1 else "")
            elif what in ("begin", "end", "undo", "redo"):
                getattr(self, what)()
            elif what == "undoNested":
                self.undo_nested()
            elif what == "disable/enable":  # registers nothing
                self.things.append(self.number)
                self.number += 1
            elif what == "discardable":
                self.need_group()
                self.open.discardable = True
            elif what == "removeAll":
                self.done, self.undone, self.open, self.path, self.asked = [], [], None, [], False
            elif what == "removeTarget":
                for side in (self.done, self.undone):
                    side[:] = [group for group in side if not (group.actions and not without_targets(group.actions))]
                if self.open:
                    self.forget(self.open.actions)
            elif what == "levels":
                self.levels = int(words[1])
                if self.levels:
                    del self.done[: max(0, len(self.done) - self.levels)]
            elif what == "event":
                self.by_event = not self.by_event
            elif what == "loop" and self.asked and self.by_event:
                self.asked = False
                self.end()
        except Refused:
            self.tell("raises NSInternalInconsistencyException")
        return [" ".join(self.told), f"{','.join(map(str, self.things))} level{len(self.path)}", self.names()]

    def forget(self, items):
        for item in items:
            if isinstance(item, list):
                had = bool(item)
                self.forget(item)
                if had and not item:
                    item.append(None)  # emptied: goes with the actions
        items[:] = [item for item in items if isinstance(item, list) and item != [None]]

    def names(self):
        top = self.open or (self.done[-1] if self.done else Group())
        undo, redo = top.name, self.undone[-1].name if self.undone else ""
        groups = self.done + ([self.open] if self.open else [])
        # The number of undos counts the closed groups one level below the open one, in the whole history.
        level = [group.actions for group in groups]
        for _ in self.path[1:]:
            level = [inner for items in level for inner in items if isinstance(inner, list)]
        count = sum(isinstance(inner, list) for items in level for inner in items) if self.path else len(self.done)
        can = f"{bool(self.done or self.open):d}{bool(self.undone):d}"
        return f"{can} '{undo}' '{redo}' '{f'Undo {undo}' if undo else 'Undo'}' '{f'Redo {redo}' if redo else 'Redo'}' d{top.discardable:d} n{count},{len(self.undone)}"

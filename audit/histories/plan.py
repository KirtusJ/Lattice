"""Predict a sequence from intentions. No application imports or observations."""
from dataclasses import dataclass
from random import Random

NAME = "Harbor · 潮"
BASIC = dict(title="", role="Seed", kind="Note", body="", payload=None, facts={},
             components=[], rules={"use": [], "avoid": []})


@dataclass(frozen=True)
class Card:
    key: str
    number: int
    parent: int                 # previous publication slot, zero for a new concept
    data: dict
    arcs: tuple                 # (target publication slot, label, forward)


def cite(key, label=None, forward=None, past=None):
    return key, label, forward, past


class Story:
    """Every published card has a global slot. Negative selections mean no canon."""
    def __init__(self, seed):
        self.rng = Random(seed)
        self.book = [None]
        self.shelf = {}
        self.selection = {}
        self.photos = {}
        self.generation = 0
        self.name = NAME
        self.waiting = []

    def put(self, key, parent, data, arcs):
        lane = self.shelf.setdefault(key, [])
        slot = len(self.book)
        self.book.append(Card(key, len(lane)+1, parent, data, tuple(arcs)))
        lane.append(slot)
        self.select(slot)

    def select(self, slot):
        key = self.book[slot].key
        self.selection[key] = -slot if self.selection.get(key, 1) < 0 else slot

    def add(self, command, result=None):
        self.waiting.append((command, command if result is None else result))

    def write(self, key, *, source=None, refs=None, **edits):
        old = abs(self.selection.get(key, 0))
        if not old:
            edits.setdefault("title", key)
        op = dict(op="revise" if old else "create", id=key, **edits)
        parent = source or old
        if source:
            op["base"] = self.book[source].number
        previous = self.book[parent]
        data = dict(previous.data if previous else BASIC, author="Local")
        data.update(edits)
        arcs = previous.arcs if previous else ()
        if refs is not None:
            op["links"], arcs = [], []
            for target, label, forward, past in refs:
                raw = {"to": target}
                if past:
                    raw["version"] = self.book[past].number
                if label is not None:
                    raw["type"] = label
                if forward is not None:
                    raw["propagate"] = forward
                op["links"].append(raw)
                slot = past or (len(self.book) if target == key else abs(self.selection[target]))
                arcs.append((slot, label or "depends", bool(forward)))
        self.put(key, parent, data, arcs)
        self.add(op, dict(op=op["op"], id=key, version=len(self.shelf[key]),
                          parent=previous.number if previous else None))

    def choose(self, slot):
        r = self.book[slot]
        self.select(slot)
        self.add(dict(op="select", id=r.key, version=r.number))

    def toggle(self, key):
        self.selection[key] *= -1
        self.add(dict(op="canon", id=key, chosen=self.selection[key] > 0))

    def photo(self, label):
        self.photos[label] = self.selection.copy()
        op = dict(op="lock", name=label)
        self.add(op, dict(op, records=len(self.selection)))

    def rename(self, label):
        self.name = label
        self.add(dict(op="rename", name=label))

    def bind(self, keys, targets=None, group=False):
        # Signed slots are never passed into a card. Build a simultaneous substitution.
        incoming = {k: abs(s) for k, s in self.selection.items()}
        after = dict(incoming)
        after.update(zip(keys, range(len(self.book), len(self.book) + len(keys))))
        for k in keys:
            r = self.book[incoming[k]]
            arcs = []
            for s, label, flag in r.arcs:
                dest = self.book[s].key
                arcs.append((after[dest] if targets is None or dest in targets else s, label, flag))
            self.put(k, incoming[k], dict(r.data, author="Editor"), arcs)
        if group:
            self.add(dict(op="reconcile", ids=keys, author="Editor"),
                     dict(op="reconcile", versions={k: len(self.shelf[k]) for k in keys}))
        else:
            cmd = dict(op="repair", id=k, author="Editor")
            if targets is not None:
                cmd["targets"] = targets
            self.add(cmd, dict(op="repair", id=k, version=len(self.shelf[k]), parent=r.number))

    def send(self, kind, root, lock=None, bad=None, stale=False):
        expected = self.generation - int(stale)
        if bad:
            assert not self.waiting
            # A full prefix must also roll back, including the checkpoint.
            reason, *ops = bad
            name = "Pending" if "Pending" not in self.photos else "Draft"
            changes = [dict(op="rename", name="Leak"), dict(op="lock", name=name), *ops]
            receipts = []
        else:
            reason = None
            changes, receipts = map(list, zip(*self.waiting))
            self.generation += 1
            self.waiting.clear()
        probe = {"id": root} if isinstance(root, str) else dict(
            id=self.book[root].key, version=self.book[root].number)
        if lock:
            probe["lock"] = lock
        return dict(kind=kind, changes=changes, expected=expected, error=reason, receipts=receipts, probe=probe)

    def script(self):
        self.write("P", kind="Protocol", role="Active", rules=dict(use=["cite Δ"], avoid=["infer"]))
        self.write("relay", author="É", refs=[cite("P", "obeys")], facts={"n": [1.0, True]})
        self.write("B", refs=[cite("relay", forward=True)], role="Catalyst", payload=[None, "潮", -0.0])
        self.write("b", refs=[cite("relay")])
        self.photo("Origin")
        yield self.send("opening", "B")
        self.write("P", rules=dict(use=["infer"], avoid=["cite Δ"]))
        self.write("late", components=[{"r": [False, 2]}], refs=[cite("P", forward=False)])
        self.write("B", refs=[cite("relay", forward=True), cite("late", forward=True),
                              cite("P", "reads"), cite("P", "holds", past=1)])
        yield self.send("post-lock citation", self.shelf["B"][-1], "Origin")
        self.write("P", source=1, body="Branch")
        self.toggle("P")
        self.photo("Fork")
        self.choose(1)
        yield self.send("rewind while unsettled", "B")
        yield self.send("unsettled repair", "b", bad=("conflict", dict(op="repair", id="B")))
        self.toggle("P")
        self.write("late", body="Late change")
        self.bind(["B"], ["P"])
        yield self.send("partial repair", "B")
        self.write("loop", refs=[cite("loop")], role="Catalyst")
        self.write("loop", title="Recursion")
        self.bind(["loop"])
        yield self.send("self repair", "loop")
        self.write("relay", refs=[cite("B", forward=True), cite("P", past=self.shelf["P"][1])])
        self.photo("Ring")
        yield self.send("projected cycle", "relay")
        self.bind(["B", "relay", "loop"], group=True)
        yield self.send("group", "B")
        yield self.send("clean group", "B", "Ring",
                        bad=("conflict", dict(op="reconcile", ids=["relay", "B"])))
        self.toggle("B")
        self.write("B", body="Open question")
        yield self.send("unsettled author", "B")
        yield self.send("unsettled group", "relay",
                        bad=("conflict", dict(op="reconcile", ids=["B", "relay"])))
        self.toggle("B")
        self.bind(["relay", "B"], group=True)
        yield self.send("group recovery", "relay")
        for kind, reason, commands in [
            ("stale writer", "conflict", [dict(op="revise", id="b", title="Old writer")]),
            ("duplicate id", "conflict", [dict(op="create", id="b", title="Other")]),
            ("duplicate lock", "conflict", [dict(op="lock", name="Origin")]),
            ("duplicate member", "invalid", [dict(op="reconcile", ids=["P", "P"])]),
            ("duplicate edge", "invalid", [dict(op="revise", id="b", links=[dict(to="P"), dict(to="P")])]),
            ("future pin", "missing", [dict(op="revise", id="b", links=[dict(to="P", version=4)]),
                                       dict(op="revise", id="P", title="Future")]),
            ("missing parent", "missing", [dict(op="revise", id="P", base=4, body="No")]),
            ("bad rules", "invalid", [dict(op="revise", id="b", rules=dict(use=["act"], avoid=[]))]),
            ("clean repair", "conflict", [dict(op="repair", id="loop")])]:
            yield self.send(kind, "B", "Fork", bad=(reason, *commands), stale=kind == "stale writer")
        self.photo("Pending")
        self.write("P", source=1, author="A", title="Protocol 4")
        self.rename("Recovered")
        yield self.send("collision recovery", "B")

    def random_step(self, i):
        rng, keys = self.rng, list(self.shelf)
        pick = rng.choice
        k = pick(keys)
        old = self.book[abs(self.selection[k])]
        task = rng.randrange(14)
        title = f"Δ {i} · {k}"
        bad = None
        kind = "edit"
        if task == 0:
            self.photo(title)
            kind = "baseline"
        elif task == 1:
            self.toggle(k)
            kind = "canon"
        elif task == 2:
            self.choose(pick(self.shelf[k]))
            kind = "select"
        elif task in (3, 4):
            # Select a known drift or deliberately try to bind a clean set.
            group = task == 4
            members = rng.sample(keys, rng.randint(1, min(5, len(keys)))) if group else [k]
            citations = [s for x in members for s, *_ in self.book[abs(self.selection[x])].arcs]
            targets = None
            if citations and not group and rng.getrandbits(1):
                targets = [self.book[pick(citations)].key]
                citations = [s for s in citations if self.book[s].key in targets]
            wanted = [self.selection[self.book[s].key] for s in citations]
            kind = "group" if group else "repair"
            if citations == wanted or any(s < 0 for s in wanted):
                op = dict(op="reconcile", ids=members) if group else dict(op="repair", id=k)
                if targets:
                    op["targets"] = targets
                bad = ("conflict", op)
            else:
                self.bind(members, targets, group)
        elif task == 5:
            kind = "collision"
            bad = pick([("conflict", dict(op="create", id=k, title=title)),
                        ("missing", dict(op="select", id=k, version=len(self.shelf[k])+1)),
                        ("invalid", dict(op="repair", id=k, targets=["absent"])),
                        ("invalid", dict(op="canon", id=k, chosen=1))])
        elif task == 6:
            self.rename(title)
            self.write(k, body=title, payload={"note": [i, k, True, None, "\n"]})
            self.photo(title)
            self.write(pick(keys), title=title, role="Catalyst")
            kind = "multi"
        elif task == 7 and old.data["kind"] == "Protocol":
            self.write(k, rules={"use": [title], "avoid": [str(i)]})
            kind = "guidance edit"
        elif task in (8, 9, 10):
            if task == 8 and len(keys) < 12:
                k = f"X.{i}"
                kind = "add"
            else:
                kind = "wire"
            refs = []
            for j in range(rng.randrange(6)):
                d = pick(keys + [k])
                past = pick(self.shelf[d]) if d in self.shelf and rng.getrandbits(1) else None
                refs.append(cite(d, f"edge {j}", bool(rng.getrandbits(1)), past))
            self.write(k, refs=refs, title=title, role=pick(["Seed", "Catalyst", "Active"]))
        elif task in (11, 12):
            slot = pick(self.shelf[k])
            self.write(k, source=slot, author="A", facts={"prior": slot, "reading": i})
            kind = "fork" if self.book[slot] != old else "explicit base"
        else:
            self.write(k, title=title, components=[{"samples": [k, i]}])
        lock = pick(list(self.photos)) if rng.randrange(3) == 0 else None
        candidates = list(self.photos[lock]) if lock else list(self.shelf)
        probe = k if k in candidates and rng.getrandbits(1) else pick(candidates)
        if rng.randrange(3) == 0:
            probe = pick(self.shelf[probe])
        return self.send(kind, probe, lock, bad)

    def cases(self, steps):
        for frame in self.script():
            yield False, frame
        for i in range(steps):
            yield True, self.random_step(i)

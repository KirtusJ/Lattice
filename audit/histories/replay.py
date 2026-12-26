"""Replay predicted histories on the actual stores. One JSON object per event."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import json
import os
import platform
import resource
import shutil
import sqlite3
import sys

from plan import NAME, Story
from projection import checksum, export, packet, predict, wire

HERE = Path(__file__).resolve().parent
FROZEN = json.loads((HERE / "holdout.json").read_bytes())


class Difference(Exception):
    pass


def same(where, wanted, got):
    if wire(wanted) == wire(got):
        return
    # Describe a first difference without hiding type changes such as true to 1.
    if type(wanted) == type(got) == dict and set(wanted) == set(got):
        for k in sorted(wanted, key=lambda k: (k == 'sha256', k)):
            same(f"{where}/{k}", wanted[k], got[k])
    elif type(wanted) == type(got) == list and len(wanted) == len(got):
        for i, (x, y) in enumerate(zip(wanted, got)):
            same(f"{where}/{i}", x, y)
    raise Difference(dict(check=where, expected=repr(wanted)[:240], observed=repr(got)[:240]))


def log(event, **info):
    print(json.dumps(dict(event=event, utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), **info),
                     sort_keys=True), flush=True)


def bundle(root):
    return checksum({name: sha256((root / name).read_bytes()).hexdigest() for name in FILES})


FILES = ["core/" + m + ".py" for m in ("__init__", "document", "storage", "workspace", "render", "query", "handoff")]
FILES += ["core/schema.sql", "backend/__init__.py", "backend/mesh.py", "backend/build/liblattice.so",
          "build/humboldt", "build/depth.hb"]


def copy_app(source, target):
    before = bundle(source)
    for name in FILES:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target / name)
    same("application copy", before, bundle(target))


class Channel:
    def __init__(self, path):
        self.path = path
        self.times = {}
        self.prev = self.saved = None
        doc = dict(format="lattice/v1", name=NAME, generation=0, heads={}, unsettled=[], revisions=[], locks=[])
        Store(path).init(doc)
        same("initial", doc, Store(path).read())

    def attempt(self, s, frame):
        try:
            receipt = Store(self.path).commit(json.loads(wire(frame["changes"])), frame["expected"])
            result = None
        except Fault as exc:
            receipt = None
            result = exc.code
        same("outcome", frame["error"], result)
        observed = Store(self.path).read()
        if result:
            same("rollback", self.prev, observed)
        # Capture new wall clock readings once, after checking cardinalities.
        expected_lens = [len(s.book)-1, len(s.photos)]
        same("cardinalities", expected_lens, [len(observed[k]) for k in ("revisions", "locks")])
        for slots, rows in ((range(1, len(s.book)), observed["revisions"]), (s.photos, observed["locks"])):
            for slot, row in zip(slots, rows, strict=True):
                if slot not in self.times:
                    value = row["created"]
                    same("UTC", True, value.endswith("Z") and datetime.fromisoformat(value).tzinfo == timezone.utc)
                    self.times[slot] = value
        predicted = export(s, self.times)
        same("workspace", predicted, observed)
        if receipt is not None:
            same("receipt", dict(changes=frame["receipts"], generation=s.generation, sha256=checksum(predicted)), receipt)
        self.prev = predicted
        return observed

    def observe(self, frame, prediction, crosscheck, doc):
        probe = frame["probe"]
        answers, warnings, order = prediction
        lock = probe.get("lock")
        for name, answer in answers.items():
            args = probe
            if name == "graph":
                args = {k: v for k, v in probe.items() if k != "version"}
            if name == "diff":
                args = {"before": lock}
            same(name, answer, query(doc, dict(args, query=name)))
        predicted = packet(self.prev, lock, answers["guidance"], warnings, order)
        size = len(wire(predicted))
        actual = query(doc, dict(probe, query="packet", budget=size))
        same("packet", predicted, actual)
        if frame["kind"] == "post-lock citation":
            self.saved = (actual, wire(predicted))
        if crosscheck:
            try:
                query(doc, dict(probe, query="packet", budget=size-1))
            except Fault as exc:
                same("budget", "too_large", exc.code)
            else:
                raise Difference(dict(check="budget", expected="too_large", observed="accepted"))
            result = check_packet(actual, against=doc, expected=predicted["sha256"])
            same("checker", [True, size, len(order)-1, len(answers["guidance"]), answers["trace"][-1]["depth"]],
                 [result[x] for x in ["ok", "bytes", "inputs", "protocols", "maxDepth"]])
        same("read purity", self.prev, doc)

    def verify(self):
        actual, original = self.saved
        same("saved packet", json.loads(original), actual)
        same("historical packet check", True, check_packet(actual, expected=actual["sha256"])["ok"])
        try:
            check_packet(actual, against=Store(self.path).read())
        except Fault as exc:
            same("old source comparison", "conflict", exc.code)
        else:
            raise Difference(dict(check="old source comparison", expected="conflict", observed="accepted"))
        result = Store(self.path).verify()
        same("verify", [True, checksum(self.prev)], [result["ok"], result["sha256"]])
        if self.path.suffix == ".json":
            same("raw document", self.prev, json.loads(self.path.read_bytes()))
            return
        # Store.verify rebuilds projections with the same writer. Compare actual
        # SQL columns with independent slot predictions too.
        refs = sorted([[r["id"], r["version"], j, arc["to"], arc["version"], arc["type"], int(arc["propagate"])]
                       for r in self.prev["revisions"] for j, arc in enumerate(r["links"])])
        heads = sorted([[k, v, int(k not in self.prev["unsettled"])] for k, v in self.prev["heads"].items()])
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            links = "SELECT source,revision,ordinal,target,pin,relation,propagate FROM links ORDER BY 1,2,3"
            selections = "SELECT id,version,settled FROM heads ORDER BY 1"
            same("SQL links", refs, [list(row) for row in db.execute(links)])
            same("SQL heads", heads, [list(row) for row in db.execute(selections)])


def tally(count, frame, prediction, cross):
    answers, warnings, order = prediction
    outcome = "reject" if frame["error"] else "accept"
    count[outcome] += 1
    count[outcome + "_" + frame["kind"]] += 1
    count["packet"] += 1
    count["checker_and_short_budget"] += int(cross)
    count["explicit_version"] += int("version" in frame["probe"])
    count["locked"] += int("lock" in frame["probe"])
    count["null_head_warning"] += int(any(r["head"] is None for r in warnings))
    count["no_canon_warning"] += int(any(r["noCanon"] for r in warnings))
    count["through_protocol"] += int(any(r["depth"] > 1 for r in answers["guidance"]))
    count["backwards_warning"] += int(any(r["head"] and r["version"] > r["head"] for r in warnings))
    count["multi_version_input"] += int(len({r["id"] for r in answers["trace"]}) < len(order))


def pair(args, index, digest, here):
    story = Story(f"{args.seed}.{index}")
    counts = Counter()
    with TemporaryDirectory(prefix="lattice-history-") as tmp:
        both = [Channel(Path(tmp) / ("study." + x)) for x in ("json", "sqlite")]
        for i, (generated, frame) in enumerate(story.cases(args.steps)):
            here.update(batch=i, kind=frame["kind"], probe=frame["probe"], changes=frame["changes"])
            prediction = predict(story, frame["probe"])
            digest.update(wire([index, i, frame, prediction]))
            cross = i % 7 == 0 or frame["kind"] in {"post-lock citation", "group", "collision recovery"}
            for channel in both:
                here.update(driver=channel.path.suffix)
                observed = channel.attempt(story, frame)
                channel.observe(frame, prediction, cross, observed)
            tally(counts, frame, prediction, cross)
            if generated:
                counts["generated_reject" if frame["error"] else "generated_accept"] += 1
        for channel in both:
            here.update(driver=channel.path.suffix)
            channel.verify()
        counts["final_verify_and_old_packet"] += 1
    return counts


def run(args):
    start = monotonic()
    deadline = start + args.seconds if args.seconds else float("inf")
    note = start
    count = Counter()
    digest = sha256()
    total = 0
    original = bundle(args.app)
    log("start", seed=args.seed, steps=args.steps, first_case=args.start, seconds=args.seconds,
        cases=args.cases, app=original, python=platform.python_version(), priority=os.nice(0),
        runner=checksum({x: sha256((HERE / x).read_bytes()).hexdigest()
                         for x in ("plan.py", "projection.py", "replay.py", "holdout.json")}))
    while (args.cases is None or total < args.cases) and monotonic() < deadline:
        index = args.start + total
        here = dict(case=index)
        try:
            count.update(pair(args, index, digest, here))
        except Difference as err:
            log("difference", **here, **err.args[0])
            return 1
        except Exception as err:
            log("error", **here, detail=repr(err))
            raise
        total += 1
        if monotonic() - note >= 120:
            note = monotonic()
            log("progress", pairs=total, seconds=round(note-start, 2), packets_per_store=count["packet"],
                predictions=digest.hexdigest())
    same("unchanged application files", original, bundle(args.app))
    cpu = sum(t for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)
              for t in resource.getrusage(who)[:2])
    if not total:
        raise RuntimeError("No pair completed")
    log("finish", pairs=total, per_store=count, seconds=round(monotonic()-start, 3),
        cpu_seconds=round(cpu, 3), predictions=digest.hexdigest())
    return 0


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--app", type=Path, default=HERE.parents[1])
    p.add_argument("--seed", type=int, default=FROZEN["pilot_seed"])
    p.add_argument("--steps", type=int, default=FROZEN["steps"])
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--cases", type=int)
    p.add_argument("--seconds", type=float)
    p.add_argument("--holdout", action="store_true")
    a = p.parse_args()
    if a.holdout:
        if a.cases is not None or a.seconds is not None or a.start != 0:
            p.error("Use --holdout by itself for the frozen run. Use --seed and --cases to repeat a range.")
        a.seed, a.seconds, a.steps = (FROZEN[k] for k in ("seed", "seconds", "steps"))
    if a.cases is None and a.seconds is None:
        a.cases = 1
    if (a.cases is not None and a.cases < 1) or (a.seconds is not None and a.seconds <= 0) or a.steps < 0:
        p.error("Require positive duration or count and nonnegative steps")
    with TemporaryDirectory(prefix="history-app-") as folder:
        copy_app(a.app.resolve(), Path(folder))
        a.app = Path(folder)
        sys.path.insert(0, folder)
        from core.document import Fault
        from core.query import query
        from core.storage import Store
        from core.handoff import check_packet
        sys.exit(run(a))

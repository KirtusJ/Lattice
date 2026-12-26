"""Rebuild expected history streams, compare receipts and count distinct repeated cases."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from replay import Story, predict, tally, wire, FROZEN, checksum

HERE = Path(__file__).resolve().parent
RUNNER = checksum({x: sha256((HERE / x).read_bytes()).hexdigest()
                   for x in ("plan.py", "projection.py", "replay.py", "holdout.json")})


def expect(ok, what):
    if not ok:
        raise ValueError(what)


class Range:
    def __init__(self, path):
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        first, *updates, last = rows
        expect(first["event"] == "start" and last["event"] == "finish" and
               all(r["event"] == "progress" for r in updates), f"Boundaries of {path.name}")
        expect(first["seed"] == FROZEN["seed"] and first["steps"] == FROZEN["steps"] and
               first["runner"] == RUNNER, "Different method or seed")
        self.name = path.name
        self.app = first["app"]
        self.start = first["first_case"]
        self.stop = self.start + last["pairs"]
        expect(0 <= self.start < self.stop and (not first["cases"] or last["pairs"] <= first["cases"]),
               "Bad range")
        self.totals = last["per_store"]
        self.seconds = last["seconds"]
        self.states = {}
        for r in updates + [last]:
            k = self.start + r["pairs"]
            expect(self.start < k <= self.stop and k >= max(self.states, default=self.start), "Bad progress")
            if k in self.states:
                expect(self.states[k] == r["predictions"], "Inconsistent duplicate checkpoint")
            self.states[k] = r["predictions"]
        self.hasher = sha256()
        self.count = Counter()

    def include(self, index, payload, counts):
        if self.start <= index < self.stop:
            self.hasher.update(payload)
            self.count.update(counts)
            if index+1 in self.states:
                expect(self.hasher.hexdigest() == self.states[index+1],
                       f"Prediction mismatch in {self.name} through index {index}")
            if index+1 == self.stop:
                expect(dict(self.count) == self.totals, "Counts differ in " + self.name)


def predict_case(index):
    story = Story(f"{FROZEN['seed']}.{index}")
    raw = bytearray()
    counts = Counter()
    for i, (generated, frame) in enumerate(story.cases(FROZEN["steps"])):
        answer = predict(story, frame["probe"])
        raw.extend(wire([index, i, frame, answer]))
        cross = i % 7 == 0 or frame["kind"] in {"post-lock citation", "group", "collision recovery"}
        tally(counts, frame, answer, cross)
        if generated:
            counts["generated_reject" if frame["error"] else "generated_accept"] += 1
    counts["final_verify_and_old_packet"] = 1
    return raw, counts


def run(replays):
    ref = Range(HERE / "long.jsonl")
    expect(ref.start == 0 and ref.stop == 826, "Unexpected original series")
    trials = [Range(path) for path in replays]
    expect(len({r.name for r in trials}) == len(trials), "Require distinct filenames")
    expect(all(r.app == trials[0].app and r.stop <= ref.stop for r in trials), "Different builds or cases")
    total, distinct, gaps = Counter(), 0, []
    for index in range(ref.stop):
        raw, counts = predict_case(index)
        ref.include(index, raw, counts)
        included = [r for r in trials if r.start <= index < r.stop]
        if included:
            total.update(counts)
            distinct += 1
            for row in included:
                row.include(index, raw, counts)
        else:
            gaps.append(index)
    print(json.dumps(dict(
        runner=RUNNER, original_app=ref.app, original_predictions=ref.hasher.hexdigest(),
        replay_app=trials[0].app if trials else None,
        intervals={r.name: {"first": r.start, "last_inclusive": r.stop-1, "seconds": r.seconds,
                            "checkpoints": len(r.states)} for r in trials},
        repeated_pairs=sum(r.stop-r.start for r in trials), distinct_pairs=distinct,
        absent_indices=gaps, distinct_per_store=total), indent=2, sort_keys=True))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("replay", type=Path, nargs="*")
    run(p.parse_args().replay)

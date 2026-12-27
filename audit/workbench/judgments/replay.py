"""Exhaust a small selection space with a known judgment join. No private inputs."""
from itertools import product
from time import perf_counter

from core.document import Fault, MAX_RECORDS, blank, digest, encoded, validate
from core.query import query
from test.test_review_context import context, create, nodes, review, scenario, write


def check():
    # Old judgment v2 is detached. v3 restores its link but descends from v2.
    # v4 forks from intact v1. Only v1 and v4 can still apply.
    base = write(scenario(), dict(op="repair", id="old"),
                 dict(op="revise", id="old", links=review("old", "data", 1)["links"]),
                 dict(op="revise", id="old", base=1, body="Rechecked", author="Later"))
    count = matches = histories = 0
    started = perf_counter()
    states = product((1, 2), (1, 2), (1, 2, 3, 4), (False, True), (False, True), (False, True))
    for pin, head, rev, subject_open, old_open, new_open in states:
        # The new output has only one input. The earlier revision's middle
        # record and the root judgment on that output must not follow it.
        doc = write(base, dict(op="revise", id="out", links=[dict(to="data", version=pin)]),
                    dict(op="select", id="data", version=head), dict(op="select", id="old", version=rev),
                    dict(op="canon", id="data", chosen=not subject_open),
                    dict(op="canon", id="old", chosen=not old_open),
                    dict(op="canon", id="new", chosen=not new_open),
                    dict(op="lock", name="Trial"))
        current = write(doc, dict(op="revise", id="data", title="Future"),
                        review("future", "data", pin, reason="Later dissent"))
        for d, scope in ((doc, {}), (current, {"lock": "Trial"})):
            before = encoded(d)
            result = context(d, **scope)
            packet = query(d, dict(query="packet", id="out", **scope))
            assert result["packetSha256"] == packet["sha256"]
            assert result["subjects"] == 2 and result.pop("sha256") == digest(result)
            expected = []
            graph = nodes(d, **scope)
            for key, version, valid, pending in (("old", 1, rev in (1, 4), old_open),
                                                 ("new", 2, True, new_open)):
                node = graph[key]
                historical = valid and not (subject_open or pending) and head != version
                assert node["historicalReview"] is historical
                assert node.get("reviewInvalid", False) is (not valid)
                assert node.get("reviewPending", False) is (valid and (subject_open or pending))
                histories += historical
                if valid and pin == version:
                    expected.append((key, version, head, pending, subject_open))
            observed = [(j["id"], j["subjectVersion"], j["subjectHead"], j["noCanon"], j["subjectNoCanon"])
                        for j in result["judgments"]]
            assert observed == expected
            assert encoded(d) == before
            count += 1
            matches += len(observed)
    print(f"{count} selections, {matches} returned judgments, {histories} historical flags, "
          f"{perf_counter() - started:.3f} s")


def crowded():
    doc = write(blank("Scale"), create("data"), review("first", "data", 1),
                dict(op="revise", id="data", body="Two"))
    template = doc["revisions"][1]
    # Construct an import with the maximum number of revisions.
    for i in range(MAX_RECORDS - len(doc["revisions"])):
        key = f"j{i}"
        doc["revisions"].append(dict(template, id=key))
        doc["heads"][key] = 1
    validate(doc)
    print(f"{len(encoded(doc))} workspace bytes")
    start = perf_counter()
    graph = query(doc, dict(query="graph"))
    seconds = perf_counter() - start
    assert sum(n["historicalReview"] for n in graph["nodes"]) == MAX_RECORDS - 2
    print(f"{len(encoded(graph))} graph bytes, {seconds:.3f} s")
    try:
        context(doc, "data", version=1)
    except Fault as exc:
        assert exc.code == "too_large"
    else:
        raise AssertionError("Expected a budget refusal")
    start = perf_counter()
    result = context(doc, "data", version=1, budget=16 * 1024 * 1024)
    seconds = perf_counter() - start
    assert len(result["judgments"]) == MAX_RECORDS - 2
    print(f"{len(encoded(result))} context bytes, {seconds:.3f} s")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    check()
    crowded()

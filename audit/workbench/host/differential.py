"""Compare a fixed request sequence with the same host before dispatcher extraction."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.document import Fault, blank, digest
from core.storage import Store
from core.web import Workspace
from core.workspace import apply


def fixed(doc, changes, generation):
    return apply(doc, changes, generation, lambda: "2026-12-01T12:00:00Z")


def exercise(path):
    store = Store(path)
    opening, _ = fixed(blank("Harbour"), [
        dict(op="create", id="x", title="Tide", facts={"reading": -0.0}),
        dict(op="create", id="y", title="Record", kind="Work item",
             links=[{"to": "x", "propagate": True}], facts={"status": "To do", "rating": 1.0}),
        dict(op="lock", name="Before"),
        dict(op="revise", id="x", body="o" * 70_000, facts={"reading": -1.0})], 0)
    store.init(opening)
    session = Workspace(store)
    token = digest(opening)
    change = dict(action="apply", changes=[dict(op="revise", id="y")], expected=1, snapshot=token)
    edit = dict(action="editor", id="y")
    read = dict(action="query", expected=1, snapshot=token)
    slice_request = dict(read, request=dict(query="slice", tick=1), compact=True)
    raw = dict(components="[]", facts='{"status":"Done","rating":1.0}', payload='{"p": -0.0}')
    batch = [
        edit, dict(edit, lock="Before"), dict(edit, forwarding=True), dict(edit, forwarding=None),
        dict(edit, id="x", forwarding=True), dict(edit, id="absent"),
        dict(read, request={"query": "summary"}), dict(read, request={"query": "show", "id": "x"}),
        dict(read, expected=0), dict(read, snapshot="0"*64), dict(read, request={}),
        dict(action="comparison", id="x", version=1, to=2),
        slice_request, dict(slice_request, indexed=True), dict(slice_request, indexed=True, lock="Before"),
        dict(slice_request, indexed=0), dict(change, lock="Before"), dict(change, snapshot=None),
        dict(change, placement=None), dict(change, worldSpan=[]), dict(change, jsonFields={"extra": 0}),
        dict(change, jsonFields={"facts": "{"}), dict(change, jsonFields=raw, worldSpan=[3, 1]),
        dict(change, jsonFields=raw, placement={"xyz": [1, 0, 0], "featured": True}, worldSpan=[1, 3]),
        edit, dict(action="apply", changes=[dict(op="rename", name="Final")], expected=2),
        dict(action="export")]
    results = []
    errors = 0
    with patch("core.storage.apply", fixed):
        for request in batch:
            try:
                outcome = session.handle(deepcopy(request))
            except Fault as exc:
                errors += 1
                outcome = exc.detail()
            results.append((outcome, digest(store.read())))
    return len(results), errors, digest(results)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        for suffix in ("json", "sqlite"):
            print(suffix, *exercise(Path(temp) / ("workspace." + suffix)))

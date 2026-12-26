"""Optional offline QA. Run after make all, with jsonschema installed."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from core.document import MAX_BYTES, Fault, blank, encoded, fields, loads, validate
from core.handoff import MAX_PACKET, check_packet
from core.query import query
from core.workspace import apply

NAMES = ("workspace", "changes", "packet")
SCHEMAS = {k: loads((HERE / f"{k}.schema.json").read_bytes()) for k in NAMES}
CHECK = {k: Draft202012Validator(s) for k, s in SCHEMAS.items()}
EXAMPLES = {k: loads((HERE / "examples" / f"{k}.json").read_bytes()) for k in NAMES}
WORKSPACE, CHANGES, PACKET = (EXAMPLES[k] for k in NAMES)
SAMPLES = [loads((ROOT / "samples" / f"{k}.json").read_bytes()) for k in ("tide", "glass-bay")]
FIXED = "2026-04-30T15:00:00Z"
DROP = object()


def altered(original, path, replacement=DROP):
    """Apply one mutation to an independent copy of a fixture."""
    value = deepcopy(original)
    parent = value
    *keys, last = path.split("/")
    for k in keys:
        parent = parent[int(k)] if isinstance(parent, list) else parent[k]
    if isinstance(parent, list):
        last = int(last)
    if replacement is DROP:
        del parent[last]
    else:
        parent[last] = replacement
    return value


# The cases below should each fail in both the schema and the Lattice runtime.
BAD_WORKSPACE = [
    ("format", "lattice/v2"), ("generation", True), ("generation", -1),
    ("name", " Needs trimming"), ("name", "Rain\u00a0"), ("name", "A\u007fB"),
    ("heads/bad id", 1), ("heads/rain", 0), ("unsettled", ["units", "units"]),
    ("unsettled",), ("locks/0/unsettled",), ("locks/0/created", FIXED + "\n"),
    ("locks/0/heads/units", None), ("revisions/0/id", "units\n"),
    ("revisions/0/rules/use", ["\u2002\t"]), ("revisions/0/kind", "Note"),
    ("revisions/0/parent", 1), ("revisions/3/parent", None),
    ("revisions/0/title", "a" * 161), ("revisions/0/created", "2026-04-30T15:00:00+00:00"),
    ("revisions/0/created", "2026-04-30T15:00:00.1234567Z"),
    ("revisions/1/links/0/version",), ("revisions/1/links/0/propagate", 1),
    ("revisions/1/links/0/extra", False), ("revisions/1/components", ["text"]),
    ("revisions/1/facts", []), ("revisions/1/payload", {"nested": [2**53]}),
    ("revisions/1/body", None), ("revisions/2/role", "Published"),
    ("revisions/2/payload",), ("revisions/2/author", ""), ("extra", "field")
]
BAD_CHANGES = [
    ("expected",), ("expected", False), ("changes", []),
    ("changes", [{"op": "rename", "name": "Rain"}] * 1001),
    ("changes/0/name", "Rain\nstudy"), ("changes/1/title",),
    ("changes/1/id", "a" * 65), ("changes/1/base", 1), ("changes/1/kind",),
    ("changes/1/rules/avoid", "text"), ("changes/2/links/0/version", None),
    ("changes/2/links/0/propagate", 0), ("changes/3/role", "seed"),
    ("changes/4/id", "chart"), ("changes/5/base", None), ("changes/5/payload",),
    ("changes/5", {"op": "revise", "id": "rain", "base": 1}),
    ("changes/5", {"op": "revise", "id": "rain", "kind": "Note",
                   "rules": {"use": ["No."], "avoid": []}}),
    ("changes/6/chosen", 1), ("changes/6", {"op": "select", "id": "rain", "version": 0}),
    ("changes/6", {"op": "repair", "id": "chart", "targets": []}),
    ("changes/6", {"op": "repair", "id": "chart", "targets": None}),
    ("changes/6", {"op": "reconcile", "ids": ["chart", "chart"]}),
    ("changes/6", {"op": "link", "id": "chart", "to": "rain"}), ("unknown", True)
]
BAD_PACKET = [
    ("format", "lattice/v1"), ("lock", ""), ("output/version", 0),
    ("inputs/0/links/0/type",), ("inputs/1/rules",), ("warnings/0/head", None),
    ("warnings/1/noCanon", "true"), ("guidance/0/depth", -1), ("guidance/0/title",),
    ("boundary",), ("sha256", "A" * 64), ("sha256", "0" * 63), ("extra", 0),
    ("output", dict(PACKET["output"], version=25001, parent=1)),
    ("warnings/0/head", 25001)
]

# These cases are structurally valid with the default format annotation policy.
# They must still fail when Lattice checks the whole document or applies a batch.
RUNTIME_WORKSPACE = [
    ("generation", 1.0), ("heads/rain", 3), ("heads/chart",), ("unsettled", ["missing"]),
    ("locks/0/heads/rain",), ("locks", WORKSPACE["locks"] * 2),
    ("revisions/1/created", "2026-02-29T15:00:00Z"),
    ("revisions/3/version", 3), ("revisions/3/parent", 2),
    ("revisions/1/links/0/version", 2),
    ("revisions/1/links", [dict(to="units", version=1, type="depends", propagate=b)
                           for b in (False, True)])
]
RUNTIME_CHANGES = [
    ("expected", 1), ("changes/2/links/0/to", "unknown"), ("changes/3/links/0/version", 2),
    ("changes/5/base", 2), ("changes/5", {"op": "revise", "id": "units", "kind": "Note"}),
    ("changes/6", {"op": "repair", "id": "rain"}),
    ("changes/6", {"op": "lock", "name": "Draft"})
]
RUNTIME_PACKET = [
    ("output/links/0/version", 2),
    ("inputs", PACKET["inputs"] + [PACKET["inputs"][0]]),
    ("inputs", PACKET["inputs"] + [WORKSPACE["revisions"][3]]),
    ("inputs", PACKET["inputs"][::-1]), ("guidance", []), ("guidance/0/depth", 1),
    ("warnings", PACKET["warnings"][::-1]), ("warnings/0/head", 1),
    # This selected head alone is in range. Chart and units need a revision
    # each, making the minimum possible source contain 25,001 revisions.
    ("warnings/0/head", 24999)
]


def submit(batch):
    fields(batch, "expected changes")
    return apply(blank("Untitled"), **batch, clock=lambda: FIXED)[0]


def packet_digest(packet):
    value = {k: v for k, v in packet.items() if k != "sha256"}
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class Exchange(unittest.TestCase):
    def test_schemas_and_shared_definitions(self):
        shared = {}
        for schema in SCHEMAS.values():
            Draft202012Validator.check_schema(schema)
            for key, definition in schema["$defs"].items():
                self.assertEqual(definition, shared.setdefault(key, definition), key)

    def test_examples_and_operations(self):
        for name, example in EXAMPLES.items():
            CHECK[name].validate(example)
        self.assertEqual(encoded(submit(CHANGES)), encoded(WORKSPACE))
        self.assertEqual(query(WORKSPACE, {"query": "packet", "id": "chart"}), PACKET)
        self.assertEqual(PACKET["warnings"], [
            dict(id="rain", version=1, head=2, noCanon=False),
            dict(id="units", version=1, head=1, noCanon=True)
        ])
        self.assertEqual(PACKET["guidance"][0]["depth"], 2)
        # A partial revision can inherit Protocol. Rollback exposes a fresh
        # mismatch even after successful repair. Reconcile both ends together.
        batch = {"expected": 1, "changes": [
            dict(op="canon", id="units", chosen=True),
            dict(op="revise", id="units", rules=dict(use=["Keep units."], avoid=[])),
            dict(op="repair", id="chart", targets=["rain"]),
            dict(op="select", id="rain", version=1),
            dict(op="reconcile", ids=["rain", "chart"])
        ]}
        CHECK["changes"].validate(batch)
        doc = apply(WORKSPACE, **batch)[0]
        CHECK["workspace"].validate(doc)
        self.assertEqual(doc["heads"], {"units": 2, "rain": 3, "chart": 3})
        packet = query(doc, dict(query="packet", id="chart"))
        CHECK["packet"].validate(packet)
        self.assertEqual(packet["warnings"], [])

    def test_packets_for_every_sample_revision(self):
        count = 0
        for doc in [WORKSPACE, *SAMPLES]:
            CHECK["workspace"].validate(validate(doc))
            snapshots = {(r["id"], r["version"]): r for r in doc["revisions"]}
            for state in [doc, *doc["locks"]]:
                for key, version in snapshots:
                    if key not in state["heads"]:
                        continue
                    request = dict(query="packet", id=key, version=version)
                    if state is not doc:
                        request["lock"] = state["name"]
                    packet = query(doc, request)
                    CHECK["packet"].validate(packet)
                    self.assertEqual(packet["sha256"], packet_digest(packet))
                    self.assertTrue(check_packet(packet, doc)["ok"])
                    self.assertEqual(packet["output"], snapshots[key, version])
                    # Independent traversal of exact links, including historical pins.
                    seen, todo = set(), [(key, version)]
                    while todo:
                        pair = todo.pop()
                        if pair not in seen:
                            seen.add(pair)
                            todo.extend((e["to"], e["version"]) for e in snapshots[pair]["links"])
                    self.assertCountEqual(packet["inputs"], [snapshots[p] for p in seen - {(key, version)}])
                    count += 1
        print(f"{count} exact packets checked", flush=True)

    def test_explicit_version_outside_lock(self):
        batch = {"expected": 0, "changes": [
            dict(op="create", id="a", title="A"),
            dict(op="lock", name="Early"),
            dict(op="create", id="b", title="B"),
            dict(op="revise", id="a", links=[{"to": "b"}])
        ]}
        CHECK["changes"].validate(batch)
        doc = submit(batch)
        CHECK["workspace"].validate(doc)
        packet = query(doc, dict(query="packet", id="a", version=2, lock="Early"))
        CHECK["packet"].validate(packet)
        self.assertTrue(check_packet(packet, doc)["ok"])
        self.assertIn(dict(id="b", version=1, head=None, noCanon=False), packet["warnings"])
        # The requested root itself must have a selected head.
        bad = altered(packet, "warnings/0/head", None)
        bad["sha256"] = packet_digest(bad)
        CHECK["packet"].validate(bad)
        with self.assertRaises(Fault):
            check_packet(bad)
        # A selected revision requires a lock entry for each direct dependency.
        # Chart v1 has no warning, so this purported lock must include rain.
        missing = altered(PACKET, "warnings/0/head", None)
        missing["lock"] = "Draft"
        missing["sha256"] = packet_digest(missing)
        CHECK["packet"].validate(missing)
        with self.assertRaises(Fault):
            check_packet(missing)

    def test_receipts_and_source_comparison(self):
        # The analogous 25,000-revision lower bound is possible.
        limit = altered(PACKET, "warnings/0/head", 24998)
        limit["sha256"] = packet_digest(limit)
        CHECK["packet"].validate(limit)
        self.assertTrue(check_packet(limit)["ok"])
        edited = altered(PACKET, "output/title", "Edited chart")
        CHECK["packet"].validate(edited)
        self.assertNotEqual(edited["sha256"], packet_digest(edited))
        with self.assertRaises(Fault) as raised:
            check_packet(edited)
        self.assertEqual(raised.exception.code, "damaged")
        # A fresh digest establishes internal consistency. Only the original
        # receipt or the actual source catches a plausible change of title.
        edited["sha256"] = packet_digest(edited)
        self.assertTrue(check_packet(edited)["ok"])
        for options in ({"against": WORKSPACE}, {"expected": PACKET["sha256"]}):
            with self.subTest(check=next(iter(options))), self.assertRaises(Fault) as raised:
                check_packet(edited, **options)
            self.assertEqual(raised.exception.code, "conflict")

    def test_packet_byte_limits(self):
        # Large guidance appears in both the Protocol and the derived guidance.
        # The complete packet can legitimately exceed the workspace cap.
        batch = {"expected": 0, "changes": [
            dict(op="create", id="p", title="Units", kind="Protocol",
                 rules=dict(use=["x" * (MAX_BYTES // 2)], avoid=[]))
        ]}
        doc = submit(batch)
        packet = query(doc, dict(query="packet", id="p", budget=MAX_PACKET))
        CHECK["packet"].validate(packet)
        self.assertGreater(check_packet(packet, doc)["bytes"], MAX_BYTES)
        del packet, doc, batch
        # Even one source record this large would exceed the workspace cap.
        bad = altered(PACKET, "output/body", "x" * MAX_BYTES)
        bad["sha256"] = packet_digest(bad)
        CHECK["packet"].validate(bad)
        with self.assertRaises(Fault):
            check_packet(bad)

    def test_python_whitespace_and_boundaries(self):
        for ch in "\t\n\r\x1c \x85\xa0\u1680\u2007\u2028\u2029\u202f\u205f\u3000\ufeff😀":
            with self.subTest(char=repr(ch)):
                name = ch + "A" + ch
                doc = dict(WORKSPACE, name=name)
                self.assertEqual(CHECK["workspace"].is_valid(doc), name == name.strip())
                if name == name.strip():
                    validate(doc)
                else:
                    with self.assertRaises(Fault):
                        validate(doc)
        batch = {"expected": 0, "changes": [
            dict(op="create", id="A" * 64, title="😀" * 160, payload=[None, -2**53 + 1, 2**53 - 1]),
            dict(op="revise", id="A" * 64, base=1, payload=None)
        ]}
        CHECK["changes"].validate(batch)
        CHECK["workspace"].validate(submit(batch))

    def test_structural_mutations_and_runtime_checks(self):
        for name, bad, extra, check in [
            ("workspace", BAD_WORKSPACE, RUNTIME_WORKSPACE, validate),
            ("changes", BAD_CHANGES, RUNTIME_CHANGES, submit),
            ("packet", BAD_PACKET, RUNTIME_PACKET, check_packet)
        ]:
            for schema_ok, cases in [(False, bad), (True, extra)]:
                for index, case in enumerate(cases):
                    with self.subTest(name=name, schema_ok=schema_ok, index=index, path=case[0]):
                        value = altered(EXAMPLES[name], *case)
                        if name == "packet" and case[0] != "sha256":
                            value["sha256"] = packet_digest(value)
                        self.assertEqual(CHECK[name].is_valid(value), schema_ok)
                        with self.assertRaises(Fault):
                            check(loads(encoded(value)))
            print(f"{name} · {len(bad)} structural cases · {len(extra)} runtime-only cases", flush=True)

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            for suffix in ("sqlite", "json"):
                db = Path(tmp) / f"rain.{suffix}"

                def run(*args, data=None, status=0, db=db):
                    outcome = subprocess.run(
                        [sys.executable, "-B", str(ROOT / "lattice"), "--db", str(db), *args],
                        input=encoded(data) if data is not None else b"", capture_output=True,
                        timeout=20
                    )
                    self.assertEqual(outcome.returncode, status, outcome.stderr)
                    return loads(outcome.stderr if status else outcome.stdout)

                with self.subTest(store=suffix):
                    run("import", "-", data=WORKSPACE)
                    self.assertEqual(encoded(run("export")), encoded(WORKSPACE))
                    self.assertEqual(run("packet", "chart"), PACKET)
                    receipt = run("check-packet", "-", "--against", "--sha256", PACKET["sha256"],
                                  data=PACKET)
                    self.assertTrue(receipt["ok"] and receipt["receiptMatched"])
                    self.assertEqual(run("apply", "-", data=CHANGES, status=3)["code"], "conflict")
                    invalid = {"expected": 1, "changes": [
                        dict(op="rename", name="Must roll back"),
                        dict(op="select", id="rain", version=99)
                    ]}
                    CHECK["changes"].validate(invalid)
                    self.assertEqual(run("apply", "-", data=invalid, status=2)["code"], "missing")
                    self.assertEqual(encoded(run("export")), encoded(WORKSPACE))
                    fresh = Path(tmp) / f"fresh.{suffix}"
                    run("init", db=fresh)
                    run("apply", "-", db=fresh, data=CHANGES)
                    doc = run("export", db=fresh)
                    CHECK["workspace"].validate(doc)
                    live = run("packet", "chart", db=fresh)
                    CHECK["packet"].validate(live)
                    self.assertEqual(live["sha256"], packet_digest(live))
                    self.assertEqual(live, query(doc, dict(query="packet", id="chart")))
                    for row in doc["revisions"] + doc["locks"]:
                        row["created"] = FIXED
                    self.assertEqual(encoded(doc), encoded(WORKSPACE))


if __name__ == "__main__":
    unittest.main()

"""Black-box tests. Run the installed-style launcher from disposable directories."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "lattice"
CAP = 16 * 1024 * 1024


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def request(i, method, **params):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params}


HELLO = request("start", "initialize", protocolVersion="2025-11-25",
                capabilities={}, clientInfo={"name": "port-test", "version": "1"})
READY = {"jsonrpc": "2.0", "method": "notifications/initialized"}


def tool(i, name, **args):
    return request(i, "tools/call", name="lattice_" + name, arguments=args)


def create(key, **fields):
    return dict(op="create", id=key, title=key, **fields)


def edit(expected, *ops):
    return {"expected": expected, "changes": list(ops)}


class PortTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="lattice-ports-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        folder = "航路 #% 02" if os.name == "nt" else "航路 #?% 02"
        self.db = self.root / folder / "plan.json"
        self.sql = self.root / folder / "plan.sqlite"

    def launch(self, *args, data=b"", db=None, status=0):
        env = dict(os.environ, HOME=str(self.root), XDG_DATA_HOME=str(self.root / "data"),
                   LATTICE_DB=str(self.db))
        if db is not None:
            args = ("--db", db, *args)
        result = subprocess.run([sys.executable, EXE, *args], cwd=self.root, input=data, env=env,
                                capture_output=True, timeout=40)
        self.assertEqual(result.returncode, status, result.stderr[:400])
        if status:
            self.assertEqual(len(result.stdout), 0)
            return result.stderr
        if args[-1] != "shell":
            self.assertEqual(result.stderr, b"")
        return result.stdout

    def cli(self, *args, **opts):
        return json.loads(self.launch(*args, **opts))

    def frames(self, *messages, write=False, db=None):
        flags = ["--allow-write"] if write else []
        stdin = b"".join((m if isinstance(m, bytes) else wire(m)) + b"\n" for m in messages)
        stdout = self.launch("mcp", *flags, data=stdin, db=db)
        self.assertTrue(stdout.endswith(b"\n"))
        return [json.loads(line) for line in stdout[:-1].split(b"\n")]

    def session(self, *calls, **opts):
        first, *results = self.frames(HELLO, READY, *calls, **opts)
        self.assertEqual(first["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual([r["id"] for r in results], [c["id"] for c in calls])
        return results

    def value(self, reply, generation):
        r = reply["result"]
        self.assertIs(r["isError"], False)
        content, = r["content"]
        self.assertEqual(content["type"], "text")
        structured = r["structuredContent"]
        self.assertEqual(wire(json.loads(content["text"])), wire(structured))
        self.assertEqual(structured["generation"], generation)
        return structured["value"]

    def rejected(self, reply, code):
        r = reply["result"]
        self.assertIs(r["isError"], True)
        self.assertNotIn("structuredContent", r)
        content, = r["content"]
        detail = json.loads(content["text"])
        self.assertEqual(detail["code"], code)
        return detail

    def test_batch_depth_excludes_transport_fields(self):
        for depth in (27, 28, 29, 30, 31):
            with self.subTest(depth=depth):
                value = 1
                for _ in range(depth):
                    value = [value]
                change = edit(0, create("track", payload=value))
                cli, rpc = [self.root / f"{tag}-{depth}.json" for tag in ("cli", "rpc")]
                for target in (cli, rpc):
                    self.cli("init", "Recordings", db=target)
                self.launch("apply", "-", data=wire(change), db=cli, status=0 if depth <= 29 else 2)
                outcome, after = self.session(tool(1, "apply", **change), tool(2, "summary"), write=True, db=rpc)
                if depth <= 29:
                    self.value(outcome, 1)
                    self.assertEqual(self.cli("show", "track", db=rpc)["payload"], value)
                else:
                    self.assertEqual(outcome["error"]["code"], -32602)
                    self.assertIn("depth", outcome["error"]["message"])
                # Two separate commits have independent creation timestamps.
                left, right = self.value(after, int(depth <= 29)), self.cli("summary", db=cli)
                for summary, target in ((left, rpc), (right, cli)):
                    self.assertEqual(summary.pop("snapshot"), digest(wire(self.cli("export", db=target))))
                self.assertEqual(left, right)

    def test_apply_with_opening_snapshot(self):
        for db in (self.db, self.sql):
            with self.subTest(db=db):
                self.cli("init", "First", db=db)
                opening = self.cli("summary", db=db)
                change = edit(0, create("item"))
                for token, code, status in ((None, "invalid", 2), ("a" * 64, "conflict", 3)):
                    result = self.cli("apply", "-", db=db, status=status, data=wire(dict(change, snapshot=token)))
                    self.assertEqual(result["code"], code)
                    self.assertEqual(self.cli("summary", db=db), opening)
                result = self.cli("apply", "-", db=db, data=wire(dict(change, snapshot=opening["snapshot"])))
                self.assertEqual(self.cli("summary", db=db)["snapshot"], result["sha256"])

    def test_literal_and_encoded_search(self):
        self.cli("init", "Dock")
        rec = create("method", facts={"label": 'Workers at "Pier 4"'},
                     components=[{"source": "June\\proofs"}], kind="Protocol",
                     payload={"outer": [{"field\nline": "port\tshift"}], "ratio": 1.0},
                     rules={"use": ['Check "volume"'], "avoid": []})
        self.cli("apply", "-", data=wire(edit(0, rec)))
        terms = ['workers at "PIER 4"', "June\\proofs", 'Check "volume"', "field\nline",
                 "port\tshift", '"ratio":1.0', r'June\\proofs', 'Absent "text"']
        calls = self.session(*(tool(i, "search", text=term) for i, term in enumerate(terms)))
        for term, response in zip(terms, calls, strict=True):
            with self.subTest(text=term):
                answer = self.cli("search", term)
                self.assertEqual(self.value(response, 1), answer)
                self.assertEqual([r["id"] for r in answer["matches"]], [] if term == terms[-1] else ["method"])

    def test_all_reads_cli_mcp_and_resources(self):
        self.cli("init", "--sample", "tide", db=self.sql)
        cases = [
            ("summary", [], {}),
            ("show", ["gauge", "--version", "1"], {"id": "gauge", "version": 1}),
            ("versions", ["gauge"], {"id": "gauge"}),
            ("compare", ["gauge", "1", "--to", "2"], {"id":"gauge", "version":1, "to":2}),
            ("packet", ["pack"], {"id": "pack"}),
            ("review-context", ["pack", "--lock", "First survey"], {"id": "pack", "lock": "First survey"}),
            ("trace", ["pack"], {"id": "pack"}),
            ("guidance", ["pack"], {"id": "pack"}),
            ("graph", ["--id", "shots"], {"id": "shots"}),
            ("slice", ["--step", "0"], {"step": 0}),
            ("impact", ["gauge"], {"id": "gauge"}),
            ("dependencies", ["pack"], {"id": "pack"}),
            ("why", ["gauge", "pack", "--reverse"], {"id": "gauge", "target": "pack", "reverse": True}),
            ("diagnostics", [], {}),
            ("diff", ["First survey"], {"before": "First survey"}),
            ("search", ["Reef", "--limit", "2", "--offset", "1"], {"text": "Reef", "limit": 2, "offset": 1}),
        ]
        resources = ("summary", "diagnostics")
        listed, *results = self.session(
            request(0, "tools/list"),
            *(tool(name, name, **args) for name, _, args in cases),
            *(request("r-" + k, "resources/read", uri="lattice://workspace/" + k) for k in resources),
            db=self.sql)
        specs = listed["result"]["tools"]
        self.assertCountEqual([s["name"] for s in specs], ["lattice_" + k for k, *_ in cases])
        self.assertTrue(all(s["annotations"]["readOnlyHint"] for s in specs))
        values = {}
        for reply, (name, flags, _) in zip(results[:len(cases)], cases, strict=True):
            with self.subTest(tool=name):
                values[name] = self.value(reply, 1)
                self.assertEqual(wire(values[name]), wire(self.cli(name, *flags, db=self.sql)))
        for reply, key in zip(results[len(cases):], resources, strict=True):
            resource, = reply["result"]["contents"]
            self.assertEqual(resource["uri"], "lattice://workspace/" + key)
            self.assertEqual(json.loads(resource["text"]), values[key])
        self.assertEqual([(v["id"], v["impact"]) for v in values["impact"]],
                         [("camera", 1), ("crew", 2), ("shots", 2), ("pack", 3)])
        route = values["why"]
        self.assertEqual(route["path"], ["gauge", "camera", "crew", "pack"])
        self.assertEqual([(g[0]["source"], g[0]["to"]) for g in route["relations"]],
                         [("camera", "gauge"), ("crew", "camera"), ("pack", "crew")])
        self.assertEqual([x["id"] for x in values["diff"]], ["gauge"])
        self.assertEqual(values["compare"]["commonAncestor"], 1)
        self.assertEqual(values["compare"]["changes"]["payload"]["before"]["cm"], 82)

    def test_cli_payload_paths_and_exchange(self):
        self.cli("init", "航路")
        data = {"facts": {"A": "Ä", "a": 2}, "components": [{"order": 2}, {"order": 1}],
                "payload": {"é": "A\0B\n𐐷\u2028", "é": ["Δ", None, 0, -0.0, True, False, 1.25, 2**53-1],
                            "created": "user value", "__proto__": {"note": "data"}},
                "body": "Sample: <i>not markup</i> \\ \n\"#\"", "author": "Example"}
        source = self.root / "draft α.json"
        source.write_bytes(wire(data))
        self.cli("create", "Case.A", "航路", "--role", "Catalyst", "--data", "@" + source.name)
        self.cli("create", "case.a", "Other", "--data", "@-", data=b'{"payload":false}')
        self.cli("link", "Case.A", "case.a", "--type", "derived from", "--propagate", "--expected", "2")
        self.cli("link", "Case.A", "case.a", "--type", "cites", "--version", "1")
        self.cli("unlink", "Case.A", "case.a", "--type", "cites")
        self.cli("revise", "Case.A", "--base", "2", "--data", '{"payload":null}')
        original = self.cli("show", "Case.A", "--version", "1")
        self.assertEqual(wire({k: original[k] for k in data}), wire(data))
        before = self.cli("show", "Case.A", "--version", "4")
        self.assertEqual(wire({k: before[k] for k in data}), wire(dict(data, author="Local")))
        self.assertEqual(before["links"], [{"to": "case.a", "type": "derived from",
                                            "version": 1, "propagate": True}])
        latest = self.cli("show", "Case.A")
        self.assertEqual((latest["version"], latest["parent"], latest["payload"]), (5, 2, None))
        self.assertIs(self.cli("show", "case.a")["payload"], False)
        self.assertEqual(self.cli("verify")["generation"], 6)
        self.assertEqual(self.cli("revise", "Case.A", "--body", "lost", "--expected", "5",
                                  status=3)["code"], "conflict")
        export = self.launch("export")
        self.assertEqual(export, self.db.read_bytes())
        self.assertTrue(self.cli("validate", "-", data=export)["ok"])
        self.assertEqual(self.cli("import", "-", data=export, db=self.sql)["sha256"], digest(export))
        target = self.root / "backup #1.json"
        self.cli("export", target, db=self.sql)
        self.assertEqual(target.read_bytes(), export)
        self.assertEqual(self.cli("export", target, db=self.sql, status=3)["code"], "conflict")
        self.assertEqual(self.cli("import", target, db=self.root / "copy.json")["sha256"], digest(export))
        reply, = self.session(tool(0, "show", id="Case.A", version=4), db=self.sql)
        self.assertEqual(wire(self.value(reply, 6)), wire(before))
        self.assertEqual(self.launch("export", db=self.sql), export)

    def test_exact_packet_branches_and_bytes(self):
        self.cli("init", "Field 🧭")
        batch = edit(0,
            create("Guide", kind="Protocol", rules={"use": ["cite α"], "avoid": ["guess"]}),
            create("Old", links=[{"to": "Guide"}, {"to": "Guide", "type": "cites"}]),
            dict(op="revise", id="Guide", rules={"use": ["guess"], "avoid": ["cite α"]}),
            create("New", links=[{"to": "Guide"}]),
            create("Private", kind="Protocol", rules={"use": ["blocked"], "avoid": []}),
            create("Stop", links=[{"to": "Private"}]),
            create("Other"),
            create("Field", role="Catalyst", payload=["🎬", None, -0.0],
                   links=[{"to": "Old", "propagate": True}, {"to": "New", "propagate": True},
                          {"to": "Stop"}]),
            dict(op="lock", name="Before"),
            dict(op="select", id="Guide", version=1),
            dict(op="canon", id="Guide", chosen=False),
            dict(op="revise", id="Field", body="later"))
        self.cli("apply", "-", data=wire(batch))
        doc = self.cli("export")
        rows = {(r["id"], r["version"]): r for r in doc["revisions"]}
        packet = self.cli("packet", "Field")
        self.assertEqual(packet["format"], "lattice/packet/v1")
        self.assertEqual(wire(packet["output"]), wire(rows["Field", 2]))
        inputs = [("New", 1), ("Old", 1), ("Stop", 1), ("Guide", 1), ("Guide", 2), ("Private", 1)]
        self.assertEqual(wire(packet["inputs"]), wire([rows[k] for k in inputs]))
        self.assertEqual(packet["guidance"], [
            {"id": "Guide", "version": v, "title": "Guide", "depth": 2, "rules": rows["Guide", v]["rules"]}
            for v in (1, 2)])
        self.assertEqual(packet["warnings"], [
            {"id": "Guide", "version": v, "head": 1, "noCanon": True} for v in (1, 2)])
        self.assertEqual(packet["sha256"], digest(wire({k: v for k, v in packet.items() if k != "sha256"})))
        locked = self.cli("packet", "Field", "--lock", "Before")
        self.assertEqual(locked["output"], rows["Field", 1])
        self.assertEqual(locked["warnings"], [{"id": "Guide", "version": 1, "head": 2, "noCanon": False}])
        size = len(wire(packet))
        self.assertEqual(self.cli("packet", "Field", "--budget", str(size)), packet)
        error = self.cli("packet", "Field", "--budget", str(size-1), status=2)
        self.assertEqual(error["code"], "too_large")
        self.assertIn(str(size), error["message"])
        good, bad, old = self.session(tool(1, "packet", id="Field", budget=size),
                                      tool(2, "packet", id="Field", budget=size-1),
                                      tool(3, "packet", id="Field", lock="Before"))
        self.assertEqual(wire(self.value(good, 1)), wire(packet))
        self.assertEqual(self.rejected(bad, "too_large"), error)
        self.assertEqual(wire(self.value(old, 1)), wire(locked))

    def test_stdio_writes_atomic_and_visible_to_cli(self):
        for db in (self.db, self.sql):
            with self.subTest(driver=db.suffix):
                self.cli("init", "--sample", "tide", db=db)
                commit = edit(1, dict(op="repair", id="camera", targets=["gauge"]),
                              dict(op="lock", name="Camera fixed"))
                failed = edit(1, create("prefix"), create("bad", links=[{"to": "absent"}]))
                denied, = self.session(tool(0, "apply", **commit), db=db)
                self.assertEqual(denied["error"]["code"], -32602)
                bad, ok, stale, packet = self.session(
                    tool(1, "apply", **failed), tool(2, "apply", **commit),
                    tool(3, "apply", **commit), tool(4, "packet", id="pack"), write=True, db=db)
                self.rejected(bad, "missing")
                receipt = self.value(ok, 2)
                self.rejected(stale, "conflict")
                doc = self.cli("export", db=db)
                self.assertEqual(receipt["sha256"], digest(wire(doc)))
                self.assertNotIn("prefix", doc["heads"])
                self.assertEqual(doc["locks"][-1]["heads"]["camera"], 2)
                pins = [(r["version"], r["links"][0]["version"], r["role"]) for r in doc["revisions"]
                        if r["id"] == "camera"]
                self.assertEqual(pins, [(1, 1, "Catalyst"), (2, 2, "Catalyst")])
                self.assertEqual(self.value(packet, 2), self.cli("packet", "pack", db=db))
                self.assertEqual([w["id"] for w in self.value(packet, 2)["warnings"]], ["camera", "gauge"])

    def test_packet_cycle_and_parallel_pins(self):
        self.cli("init", "Survey")
        batch = edit(0, create("A"), create("B", links=[{"to": "A"}]),
                     dict(op="revise", id="A", links=[{"to": "B"}]),
                     create("C", links=[{"to": "A", "version": 1, "type": "compares"},
                                        {"to": "A", "version": 2, "type": "uses"}]))
        self.cli("apply", "-", data=wire(batch))
        self.cli("reconcile", "A", "B", "--expected", "1")
        current, historical = self.session(tool(1, "packet", id="A"), tool(2, "packet", id="C"))
        current, historical = self.value(current, 2), self.value(historical, 2)
        self.assertEqual(current["warnings"], [])
        self.assertEqual(current["output"]["version"], 3)
        self.assertEqual(current["output"]["links"][0]["version"], 2)
        cited, = current["inputs"]
        self.assertEqual((cited["id"], cited["version"], cited["links"][0]["version"]), ("B", 2, 3))
        for key in ("inputs", "warnings"):
            self.assertEqual([(r["id"], r["version"]) for r in historical[key]],
                             [("A", 1), ("A", 2), ("B", 1)])
        relations, = self.cli("why", "C", "A")["relations"]
        self.assertEqual([(r["type"], r["version"]) for r in relations], [("compares", 1), ("uses", 2)])

    def test_abbreviations_do_not_enable_writes(self):
        self.cli("init", "--sample", "tide")
        self.assertEqual(self.cli("mcp", "--a", status=2)["code"], "usage")
        self.assertEqual(self.cli("rename", "changed", "--exp", "1", status=2)["code"], "usage")
        self.assertEqual(self.cli("summary")["generation"], 1)

    def test_handshake_and_fault_recovery(self):
        self.cli("init", "--sample", "tide")
        malformed = dict(HELLO, id=0, params=dict(HELLO["params"], clientInfo={}))
        replies = self.frames(
            request(1, "tools/list"), malformed, HELLO,
            dict(READY, params=[]), request(2, "resources/list"), READY,
            b'{"incomplete":', b'{"duplicate":1,"duplicate":2}', b'\xff',
            request(3, "missing"), request(4, "resources/read", uri="lattice://workspace/missing"),
            request(5, "tools/call", name="lattice_summary", arguments={"query": "graph"}),
            tool(6, "summary"), request(7, "ping"))
        self.assertEqual([(r["id"], r.get("error", {}).get("code")) for r in replies], [
            (1, -32002), (0, -32602), ("start", None), (2, -32002),
            (None, -32700), (None, -32700), (None, -32700),
            (3, -32601), (4, -32002), (5, -32602), (6, None), (7, None)])
        self.assertEqual(self.value(replies[-2], 1), self.cli("summary"))
        self.assertEqual(replies[-1]["result"], {})

    def test_null_arguments_never_select_defaults(self):
        self.cli("init", "--sample", "tide")
        before = self.launch("export")
        attempts = [
            tool(1, "impact", id=None),
            tool(2, "show", id="gauge", version=None),
            tool(3, "diff", before=None),
            tool(4, "graph", lock=None),
            tool(5, "apply", **edit(1, dict(op="repair", id="camera", targets=None))),
            tool(6, "apply", **edit(1, dict(op="revise", id="camera", base=None, body="edited"))),
        ]
        for attempt in attempts:
            with self.subTest(id=attempt["id"]):
                # Isolate even the negative controls. A broken writer must not
                # turn a later malformed operation into a stale-generation case.
                db = self.root / f"case-{attempt['id']}.json"
                db.write_bytes(before)
                reply, = self.session(attempt, write=True, db=db)
                self.rejected(reply, "invalid")
                self.assertEqual(db.read_bytes(), before)

    def test_workspace_byte_limit_pipes(self):
        self.cli("init", "--sample", "tide")
        doc = self.cli("export")
        doc["revisions"][0]["body"] += "x" * (CAP - len(wire(doc)))
        payload = wire(doc)
        self.assertEqual(len(payload), CAP)
        self.db.write_bytes(payload)
        self.assertEqual(self.cli("verify")["sha256"], digest(payload))
        for flags in ((), ("--pretty",)):
            with self.subTest(flags=flags):
                result = self.launch(*flags, "export")
                self.assertEqual(len(result), CAP)
                self.assertEqual(digest(result), digest(payload))
                self.assertTrue(self.cli("validate", "-", data=result)["ok"])
        self.assertEqual(self.cli("validate", "-", data=payload + b" ", status=2)["code"], "invalid")

    def test_mcp_result_ceiling_and_frame_recovery(self):
        self.cli("init", "--sample", "tide")
        doc = self.cli("export")
        limit = 2 * 1024 * 1024
        exact, over = doc["revisions"][:2]
        for target, row in ((limit, exact), (limit + 1, over)):
            row["body"] += "x" * (target - len(wire({"generation": 1, "value": row})))
        self.db.write_bytes(wire(doc))
        first, second, third = self.session(
            tool(1, "show", id=exact["id"], version=1),
            tool(2, "show", id=over["id"], version=1), tool(3, "summary"))
        self.assertEqual(digest(wire(self.value(first, 1))), digest(wire(exact)))
        self.rejected(second, "too_large")
        self.assertEqual(self.value(third, 1)["records"], 6)
        # Force the line reader to drain part of one frame, then retain the next.
        huge = wire(request(4, "ping")).ljust(CAP + 32)
        bad, ok = self.frames(huge, request(5, "ping"))
        self.assertEqual(bad["error"]["code"], -32700)
        self.assertEqual((ok["id"], ok["result"]), (5, {}))

    def test_invalid_import_and_cli_shell(self):
        self.cli("init", "--sample", "tide")
        before = self.launch("export")
        bad = json.loads(before)
        raw = wire(bad)
        bad["revisions"][0]["links"] = [dict(to="camera", version=999, type="cites", propagate=False)]
        duplicate = b'{"name":"extra",' + raw[1:]
        for index, data in enumerate((wire(bad), raw[:-1], duplicate, b'\xff')):
            with self.subTest(case=index):
                db = self.root / f"invalid-{index}.sqlite"
                self.assertEqual(self.cli("import", "-", data=data, db=db, status=2)["code"], "invalid")
                self.assertFalse(db.exists())
        for raw in (b'{"expected":1,"expected":1,"changes":[{"op":"rename","name":"X"}]}',
                    wire(edit(True, create("X"))), wire(edit(1, create("X", payload=None), create("X2", links=None)))):
            self.assertEqual(self.cli("apply", "-", data=raw, status=2)["code"], "invalid")
        line = b'rename Unwanted\nexport other.json\nshow --help\nshow "\nshow gauge --lock "First survey"\nexit\n'
        shown = self.cli("shell", data=line)
        self.assertEqual(shown, self.cli("show", "gauge", "--version", "1"))
        self.assertFalse((self.root / "other.json").exists())
        self.assertEqual(self.launch("export"), before)


if __name__ == "__main__":
    unittest.main()

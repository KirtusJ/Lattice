"""Timeout recovery, MCP result contracts and empty interactive lines."""
from contextlib import closing, redirect_stderr
from http.client import HTTPConnection
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core import cli, mcp_stdio, render
from core.document import blank
from core.query import query
from core.sample import example
from core.storage import Store
from core.web import Local
from core.workspace import apply
from test.test_ports import EXE, HELLO, READY, create, request, tool, wire


def stdio(store, *calls):
    data = b"".join(wire(msg) + b"\n" for msg in (HELLO, READY, *calls))
    incoming = SimpleNamespace(buffer=BytesIO(data))
    outgoing = SimpleNamespace(buffer=BytesIO())
    with patch.multiple(sys, stdin=incoming, stdout=outgoing):
        mcp_stdio.serve(store)
    _, *replies = map(json.loads, outgoing.buffer.getvalue().splitlines())
    return replies


def stalled_child():
    return patch("core.render.subprocess.run", side_effect=subprocess.TimeoutExpired("humboldt", 8))


class TransportTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.store = Store(Path(workspace.name) / "tide.json")
        self.store.init(example(True))

    def test_check_timeout_cli(self):
        packet = query(self.store.read(), dict(query="packet", id="pack"))
        source = self.store.path.with_name("packet.json")
        source.write_bytes(wire(packet))
        target = source.with_suffix(".html")
        for args in (["check-packet", str(source)], ["report", str(source), str(target)]):
            argv = ["lattice", "--db", str(self.store.path), *args]
            with (self.subTest(command=args[0]), patch.object(sys, "argv", argv),
                  redirect_stderr(StringIO()) as stderr, stalled_child()):
                self.assertEqual(cli.main(), 1)
                detail = json.loads(stderr.getvalue())
                self.assertEqual(detail["code"], "io")
                self.assertIn("Humboldt timed out", detail["message"])
                self.assertFalse(target.exists())

    def test_render_timeout_http_and_recovery(self):
        with Local(self.store, 0) as server:
            thread = Thread(target=server.serve_forever, args=(0.02,))
            thread.start()

            def rows():
                headers = {"Origin": "http://" + server.host, "X-Lattice": server.token,
                           "Content-Type": "application/json"}
                with closing(HTTPConnection(server.host, timeout=5)) as client:
                    client.request("POST", "/api", wire(dict(action="rows", ids=["gauge"])), headers)
                    response = client.getresponse()
                    self.assertEqual(response.getheader("Content-Type"), "application/json")
                    return response.status, json.loads(response.read())

            try:
                with stalled_child():
                    status, detail = rows()
                self.assertEqual(status, 500)
                self.assertIn("Humboldt timed out", detail["message"])
                status, result = rows()
                self.assertEqual(status, 200)
                self.assertIn("Tide gauge", result["html"])
            finally:
                server.shutdown()
                thread.join()

    def test_injected_mcp_timeout_retains_id(self):
        # Current MCP reads use Canary. Inject a Humboldt call to test the error path.
        def via_humboldt(doc, req):
            return render.native("depth", b"1 0\n")

        # Also check a timeout escaping the query directly, without translation.
        for ident, failure in (("trace-7", via_humboldt), (7, subprocess.TimeoutExpired("child", 8))):
            with (self.subTest(ident=ident), stalled_child(),
                  patch.object(mcp_stdio, "query", side_effect=failure)):
                failed, ok = stdio(self.store, tool(ident, "summary"), request(0, "ping"))
                self.assertEqual((failed["id"], failed["error"]["code"]), (ident, -32603))
                self.assertEqual((ok["id"], ok["result"]), (0, {}))

    def test_diagnostics_utf8_limit_and_recovery(self):
        # Distinct labels on parallel links give a real, multibyte drift report.
        doc, _ = apply(blank("Tide"), [
            create("a"), create("b", links=[dict(to="a", type=str(i)) for i in range(4096)]),
            dict(op="revise", id="a", title="Changed")], 0)
        links = doc["revisions"][1]["links"]
        limit = 2 * 1024 * 1024
        diag = dict(query="diagnostics")
        width, extra = divmod(limit - len(wire(query(doc, diag))), len(links))
        for i, link in enumerate(links):
            waves, dots = divmod(width + (i < extra), 4)
            link["type"] += "🌊" * waves + "." * dots
        read = request(0, "resources/read", uri="lattice://workspace/diagnostics")
        for delta in (0, 1):
            links[0]["type"] += "." * delta
            expected = wire(query(doc, diag))
            self.assertEqual(len(expected), limit + delta)
            store = Store(self.store.path.with_name(f"drift-{delta}.json"))
            store.init(doc)
            reply, ok = stdio(store, read, tool(1, "summary"))
            self.assertEqual(reply["id"], 0)
            self.assertEqual(ok["result"]["structuredContent"]["value"]["records"], 2)
            if delta == 0:
                self.assertEqual(reply["result"]["contents"][0]["text"].encode(), expected)
            else:
                self.assertLess(len(wire(reply)), 512)
                self.assertNotIn("result", reply)
                self.assertEqual(reply["error"]["code"], -32010)
                self.assertIn("2 MiB", reply["error"]["message"])
                self.assertEqual(reply["error"].get("data"), {
                    "reason": "resource_too_large", "limitBytes": limit, "retryable": False})

    def test_advertised_output_matches_each_tool(self):
        inputs = dict(id="gauge", target="pack", version=1, before="First survey", text="Pier",
                      expected=1, changes=[dict(op="lock", name="Verified")])
        for writable, version in ((False, "2025-06-18"), (True, "2025-11-25")):
            server = mcp_stdio.Server(self.store, writable=writable)
            hello = server.handle(dict(HELLO, params=dict(HELLO["params"], protocolVersion=version)))
            self.assertEqual(hello["result"]["protocolVersion"], version)
            server.handle(READY)
            specs = server.handle(request(0, "tools/list"))["result"]["tools"]
            self.assertEqual(any(t["name"] == "lattice_apply" for t in specs), writable)
            for i, spec in enumerate(specs, 1):
                args = {k: inputs[k] for k in spec["inputSchema"]["required"]}
                call = request(i, "tools/call", name=spec["name"], arguments=args)
                result = server.handle(call)["result"]
                self.assertIs(result["isError"], False)
                obj = result["structuredContent"]
                self.assertEqual(json.loads(result["content"][0]["text"]), obj)
                schema = spec["outputSchema"]
                self.assertEqual(schema["type"], "object")
                self.assertCountEqual(schema["required"], ("generation", "value"))
                props = schema["properties"]
                self.assertEqual(props["generation"], {"type": "integer", "minimum": 0})
                self.assertIs(type(obj["generation"]), int)
                self.assertGreaterEqual(obj["generation"], 0)
                self.assertEqual(props["value"]["type"], {dict: "object", list: "array"}[type(obj["value"])])

    def test_shell_skips_blank_lines_until_exit_or_eof(self):
        for end in (b"", b"  quit  \nsummary\n", b"exit\nsummary\n"):
            with self.subTest(end=end):
                result = subprocess.run([sys.executable, EXE, "--db", self.store.path, "shell"], capture_output=True,
                                        input=b"\n \t\r\nsummary\n\n" + end, timeout=5, check=True)
                self.assertTrue(result.stdout, "The shell exited before reading summary")
                self.assertEqual(json.loads(result.stdout), query(self.store.read(), dict(query="summary")))

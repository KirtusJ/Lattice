"""Black-box CLI, MCP and HTTP exchange. Run after make all on Linux."""
from contextlib import contextmanager
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import select
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from test import test_ports as ports


@contextmanager
def serve(path):
    with subprocess.Popen([ports.EXE, "--db", path, "serve", "--port", "0"],
                          cwd=path.parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as server:
        try:
            if not select.select([server.stdout], [], [], 10)[0]:
                raise TimeoutError("No start notice")
            match = re.search(rb"http://127\.0\.0\.1:(\d+)/", server.stdout.readline())
            if not match:
                raise RuntimeError("Local server did not start. Check make all.")
            yield int(match[1])
        finally:
            if server.poll() is None:
                server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()


class Crossover(unittest.TestCase):
    def http(self, route="/api", body=None, status=200):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            if body is None:
                connection.request("GET", route)
            else:
                connection.request("POST", route, body=ports.wire(body), headers=self.headers)
            response = connection.getresponse()
            raw = response.read()
            self.assertEqual(response.status, status)
            self.assertEqual(int(response.getheader("Content-Length")), len(raw))
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return raw
        finally:
            connection.close()

    def api(self, action, status=200, **params):
        return json.loads(self.http(body=dict(action=action, **params), status=status))

    def exercise(self, db, driver, destination):
        p = self.client
        p.cli("init", "--sample", "tide", db=db)
        payload = [None, False, -0.0, 0, {"raw": "line 1\nline 2 🧭", "labels": ["é", "é"]}]
        with serve(db) as self.port:
            page = self.http("/")
            session = re.search(rb'<meta name="lattice-session" content="([^"]+)">', page)
            if not session:
                self.fail("No session marker")
            self.headers = {"Origin": "http://127.0.0.1:" + str(self.port),
                            "Content-Type": "application/json", "X-Lattice": session[1].decode()}
            first = self.api("state")
            self.assertEqual((first["driver"], first["generation"]), (driver, 1))
            self.assertEqual(self.api("command", text='show gauge --lock "First survey"')["version"], 1)
            self.api("command", text="rename Oops", status=400)
            self.api("apply", lock="First survey", status=400, **ports.edit(1, ports.create("Oops")))

            # Keep the same server and session alive across all three writers.
            batch = ports.edit(1, ports.create("sample", links=[{"to": "camera"}], payload=payload))
            p.cli("apply", "-", db=db, data=ports.wire(batch))
            self.assertEqual(self.api("generation")["generation"], 2)
            sample = self.api("query", request={"query": "show", "id": "sample"})
            self.assertEqual(ports.wire(sample["payload"]), ports.wire(payload))
            change = ports.edit(2, {"op": "repair", "id": "camera", "targets": ["gauge"]})
            reply, = p.session(ports.tool(1, "apply", **change), db=db, write=True)
            receipt = p.value(reply, 3)
            self.assertEqual(self.api("apply", status=409, **change)["code"], "conflict")
            self.assertEqual(self.api("state")["generation"], 3)
            self.assertEqual(self.api("panel", id="camera")["version"], 2)
            self.assertEqual(self.api("panel", lock="First survey", id="camera")["version"], 1)
            self.assertEqual(ports.digest(self.http(body={"action": "export"})), receipt["sha256"])

            self.api("apply", **ports.edit(3, dict(op="repair", id="sample"), dict(op="lock", name="Final")))
            packet = self.api("command", text='packet sample --lock "Final"')
            self.assertEqual(ports.wire(packet["output"]["payload"]), ports.wire(payload))
            self.assertEqual(packet["output"]["links"][0]["version"], 2)
            self.assertEqual(packet["warnings"], [])
            reply, = p.session(ports.tool(2, "packet", id="sample", lock="Final"), db=db)
            self.assertEqual(ports.wire(packet), ports.wire(p.value(reply, 4)))
            self.assertEqual(ports.wire(packet), ports.wire(p.cli("packet", "sample", "--lock", "Final", db=db)))

            exported = self.http(body={"action": "export"})
            self.assertEqual(exported, p.launch("export", db=db))
            self.assertEqual(self.api("verify")["sha256"], ports.digest(exported))
            damaged = json.loads(exported)
            damaged["revisions"][2]["links"][0]["version"] = 999
            route = "/import/" + destination
            self.http(route, damaged, status=400)
            self.assertEqual(len(self.api("spaces")), 1)
            key = json.loads(self.http(route, json.loads(exported)))["key"]
            self.assertEqual(self.api("verify", space=key)["driver"], destination)
            self.assertEqual(self.http(body={"space": key, "action": "export"}), exported)
            self.assertEqual(len(self.api("spaces")), 2)

    def test_open_web_session(self):
        self.client = ports.PortTests()
        self.client.setUp()
        self.addCleanup(self.client.doCleanups)
        for path, driver, dest in ((self.client.sql, "sqlite", "document"),
                                   (self.client.db, "document", "sqlite")):
            with self.subTest(driver=driver):
                self.exercise(path, driver, dest)


if __name__ == "__main__":
    unittest.main()

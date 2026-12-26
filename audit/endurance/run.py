"""Elapsed-time endurance test of a frozen checkout. Emits one JSON object per observation."""
from contextlib import ExitStack
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import select
import subprocess
from tempfile import TemporaryDirectory
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "audit" / "ports"))
from loopback import serve, ports


def rss(pid):
    return int(next(s.split()[1] for s in Path(f"/proc/{pid}/status").read_text().splitlines() if s.startswith("VmRSS:")))


def event(**fields):
    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **fields}), flush=True)


class Client:
    def __init__(self, stack, root, browser, suffix):
        self.driver = suffix
        self.db = root / ("run." + suffix)
        self.cmd = [ROOT / "lattice", "--db", self.db]
        self.cli("init", "--sample", "glass-bay")
        port = stack.enter_context(serve(self.db))
        self.page = browser.new_page(viewport={"width": 1280, "height": 840})
        stack.callback(self.page.close)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{port}/")
        self.page.locator(".vertex").first.wait_for()
        self.proc = subprocess.Popen(self.cmd + ["mcp", "--allow-write"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        stack.callback(self.stop)
        assert self.rpc(ports.HELLO)["serverInfo"]["name"] == "lattice"
        self.proc.stdin.write(ports.wire(ports.READY) + b"\n")
        self.proc.stdin.flush()
        self.snapshot = self.cli("show", "gauge", "--version", "1")
        self.received = 0

    def stop(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.proc.stdout.close()

    def cli(self, *args):
        return json.loads(subprocess.check_output(self.cmd + list(args), timeout=20))

    def rpc(self, obj):
        self.proc.stdin.write(ports.wire(obj) + b"\n")
        self.proc.stdin.flush()
        if not select.select([self.proc.stdout], [], [], 15)[0]:
            raise TimeoutError("No MCP answer")
        answer = json.loads(self.proc.stdout.readline())
        assert answer["id"] == obj["id"] and "error" not in answer
        return answer["result"]

    def http(self, obj):
        return self.page.evaluate("""async input=>{
          const resp=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json',
            'X-Lattice':document.querySelector('meta[name=lattice-session]').content},body:JSON.stringify(input)})
          if(!resp.ok) throw Error('unexpected HTTP '+resp.status)
          return await resp.json()
        }""", obj)

    def step(self, i):
        start = time.monotonic()
        title = f"Observation {i} · 潮"
        change = {"op": "revise", "id": "gauge", "title": title,
                  "payload": {"batch": i, "cm": 100 + i % 10, "null": None, "unit": "cm"}}
        ops = [change]
        if i % 8 == 0:
            ops.append({"op": "lock", "name": f"Check {i}"})
        if i % 3 == 1:
            res = self.rpc(ports.tool(i*10, "apply", changes=ops, expected=i))
            assert res["structuredContent"]["generation"] == i + 1
        elif i % 3 == 2:
            assert self.http({"action": "apply", "changes": ops, "expected": i})["generation"] == i + 1
        else:
            data = subprocess.check_output(self.cmd + ["apply", "-"], input=ports.wire(ports.edit(i, *ops)), timeout=20)
            assert json.loads(data)["generation"] == i + 1
        assert self.rpc(ports.tool(i*10+1, "apply", changes=ops, expected=i))["isError"]
        state = self.http({"action": "state"})
        g = next(n for n in state["nodes"] if n["id"] == "gauge")
        assert state["generation"] == i + 1 and g["title"] == title and g["version"] == i + 2
        current = self.rpc(ports.tool(i*10+2, "show", id="gauge"))["structuredContent"]
        assert current["value"] == self.cli("show", "gauge") and current["value"]["payload"] == change["payload"]
        pkt = self.rpc(ports.tool(i*10+3, "packet", id="pack"))["structuredContent"]["value"]
        assert pkt == self.http({"action":"command", "text":"packet pack"})
        assert self.snapshot in pkt["inputs"]
        if i % 4 == 0:
            assert self.cli("show", "gauge", "--lock", "First survey") == self.snapshot
        if i % 10 == 0:
            assert self.cli("verify")["ok"]
            self.page.reload()
            self.page.locator(".vertex").first.wait_for()
        # Render the actual graph for the new generation. The text is shortened
        # on the map, so compare the accessible name instead of the caption.
        self.page.wait_for_function("""t=>document.querySelector('[data-node=gauge]')
             ?.getAttribute('aria-label')?.startsWith(t+',')""", arg=title, timeout=15500)
        assert not self.errors, self.errors
        self.received += 1
        return {"driver": self.driver, "i": i, "ms": round((time.monotonic()-start)*1000),
                "mcp_kib": rss(self.proc.pid), "bytes": self.db.stat().st_size,
                "generation": i + 1, "packet": sha256(ports.wire(pkt)).hexdigest()[:12]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chromium", required=True)
    p.add_argument("--cycles", type=int, default=3)
    p.add_argument("--interval", type=int, default=15)
    a = p.parse_args()
    with ExitStack() as stack:
        root = Path(stack.enter_context(TemporaryDirectory()))
        pw = stack.enter_context(sync_playwright())
        browser = pw.chromium.launch(executable_path=a.chromium, args=["--disable-gpu","--disable-dev-shm-usage"])
        stack.callback(browser.close)
        clients = [Client(stack, root, browser, k) for k in ("sqlite","json")]
        start = time.monotonic()
        event(kind="start", cycles=a.cycles, interval=a.interval, browser=browser.version)
        for i in range(1, a.cycles + 1):
            time.sleep(max(0, start + (i-1)*a.interval - time.monotonic()))
            for c in clients:
                event(kind="step", **c.step(i))
        event(kind="finish", seconds=round(time.monotonic()-start, 1),
              observations=[c.received for c in clients], verified=[c.cli("verify") for c in clients])


if __name__ == "__main__":
    main()

"""Paced, closed-loop local test. Never accepts a database path."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from collections import Counter
import argparse
import http.client
import json
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.document import Fault, blank, digest, loads
from core.storage import Store
from core.workspace import apply
from test_region_host import post


def require(condition, context):
    if not condition:
        raise AssertionError(context)


def launch(stack, directory, ext):
    store = Store(directory / ("coast." + ext))
    # 16 physically coincident rings, deliberately interleaved by id.
    place = {"type": "lattice/placement/v1", "xyz": [0, 0, 0], "featured": False}
    ops = [dict(op="create", id=f"leaf{i:03}", title=f"Reading {i}", components=[place]) for i in range(256)]
    ops += [dict(op="revise", id=f"leaf{i:03}", base=1,
                 links=[dict(to=f"leaf{(i+16)%256:03}", type="uses")]) for i in range(256)]
    doc = apply(blank("Run 1"), ops, 0, lambda: "2026-12-26T00:00:00Z")[0]
    # Make mutually selected fixtures using the canonical import path.
    for revision in doc["revisions"]:
        for link in revision["links"]:
            link["version"] = 2
    store.init(doc)
    if ext == "sqlite":
        db = sqlite3.connect(store.path)
        require(db.execute("pragma journal_mode=wal").fetchone()[0] == "wal", "no WAL")
        stack.callback(db.close)
    proc = stack.enter_context(subprocess.Popen(
        [ROOT / "lattice", "--db", store.path, "serve", "--announce", "--port", "0", "--workers", "8"],
        stdout=subprocess.PIPE))
    stack.callback(proc.terminate)
    info = json.loads(proc.stdout.readline())
    host = info["url"].split("/")[2]
    with closing(http.client.HTTPConnection(host, timeout=4)) as client:
        client.request("GET", "/regions")
        token = re.search(rb'name="lattice-session" content="([^"]+)"', client.getresponse().read())[1]
    return SimpleNamespace(store=store, host=host, token=token.decode(), proc=proc, generation=1)


def measure(seconds):
    stats = Counter()
    latencies = []
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack, ThreadPoolExecutor(6) as pool:
        services = [launch(stack, Path(tmp), ext) for ext in ("sqlite", "json")]
        start = time.monotonic()
        turn = 0
        while time.monotonic()-start < seconds or turn < 2:
            server = services[turn % 2]
            before = server.store.read()
            snapshot = digest(before)
            generation = server.generation
            name = "Run " + str(generation)
            require(before["generation"] == generation and before["name"] == name, "lost update")
            status, raw = post(server, {"action": "region"})
            frame = loads(raw)
            require(status == 200 and frame["snapshot"] == snapshot and frame["count"] == 256, "bad root")
            require(len(frame["groups"]) == 16 and not frame["nodes"], "unexpected top shape")
            changes = [{"op": "rename", "name": "Run " + str(generation+1)}]
            barrier = threading.Barrier(6)

            def compete(index):
                barrier.wait(10)
                begin = time.perf_counter()
                if index == (turn // 2) % 2:
                    time.sleep(.04)  # vary which writer gets a head start
                if index == 0:
                    try:
                        server.store.commit(changes, generation, snapshot=snapshot)
                        return "disk", 200, 0
                    except Fault as exc:
                        require(exc.code == "conflict", exc)
                        return "disk", 409, 0
                if index == 1:
                    code, _ = post(server, dict(action="apply", expected=generation, snapshot=snapshot,
                                                changes=changes))
                    return "http", code, 0
                key = frame["groups"][(turn+index) % 16]["key"]
                code, response = post(server, dict(action="region", key=key, snapshot=snapshot))
                elapsed = (time.perf_counter()-begin)*1000
                if code == 200:
                    child = loads(response)
                    require((child["key"], child["name"], child["generation"], child["snapshot"]) ==
                            (key, name, generation, snapshot), "mixed frame")
                    require(len(child["nodes"]) == len(child["edges"]) == 16 and not child["omitted"],
                            "spatial tie lost a ring")
                    ids = [int(n["id"][4:]) for n in child["nodes"]]
                    require({(ids[i], ids[j]) for i, j in child["edges"]} ==
                            {(i, (i+16) % 256) for i in ids}, "wrong ring")
                return "read", code, elapsed

            batch = list(pool.map(compete, range(6)))
            require(sorted([batch[0][1], batch[1][1]]) == [200, 409], batch)
            for method, code, elapsed in batch:
                require(code in (200, 409), batch)
                stats[f"{server.store.driver}/{method}/{code}"] += 1
                if method == "read" and code == 200:
                    latencies.append(elapsed)
            require(post(server, dict(action="region", snapshot=snapshot))[0] == 409, "accepted old root")
            stats["oldRootRefused"] += 1
            server.generation += 1
            turn += 1
            if turn % 60 == 0:
                print(json.dumps(dict(rounds=turn, stats=stats)), flush=True)
            time.sleep(max(0, start + min(seconds, turn*2) - time.monotonic()))
        for server in services:
            require(server.store.read()["generation"] == server.generation, "wrong final state")
            server.store.verify()
            server.proc.send_signal(signal.SIGTERM)
            require(server.proc.wait(6) == 0, "shutdown")
        ordered = sorted(latencies)
        print(json.dumps(dict(rounds=turn, stats=stats, seconds=round(time.monotonic()-start, 3),
                              successfulChildMs={q:round(ordered[(len(ordered)-1)*q//100], 3)
                                                 for q in [50, 95, 99, 100] if ordered})), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=8)
    measure(parser.parse_args().seconds)

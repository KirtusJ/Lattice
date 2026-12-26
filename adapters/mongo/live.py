"""Local-only integration replay. Creates and stops its own throwaway mongod."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import tempfile
from threading import Barrier
import time
from unittest.mock import patch

from bson import BSON
import pymongo
from pymongo import MongoClient
from pymongo.errors import AutoReconnect
from pymongo.write_concern import WriteConcern

from core.document import Fault, digest, encoded
from core.storage import Store
from . import archive as a
from .checks import ROOT, cli, fixture, full_snapshot


def check(condition, note):
    if not condition:
        raise RuntimeError(note)


@contextmanager
def private_server(executable, folder, abrupt=False):
    # No server, path, URI or credentials are accepted from the environment.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    dbpath = folder / "db"
    dbpath.mkdir(exist_ok=True)
    log = folder / "server.log"
    with log.open("wb") as out:
        proc = subprocess.Popen(
            [executable, "--dbpath", dbpath, "--bind_ip", "127.0.0.1", "--port", str(port),
             "--nounixsocket", "--wiredTigerCacheSizeGB", "0.25", "--setParameter",
             "diagnosticDataCollectionEnabled=false"],
            cwd=folder, stdout=out, stderr=out, env={"HOME": str(folder), "PATH": os.defpath})
        try:
            for _ in range(400):
                check(proc.poll() is None, "Disposable server startup failed")
                if b"Waiting for connections" in log.read_bytes():
                    break
                time.sleep(.05)
            else:
                raise RuntimeError("Disposable server did not become ready")
            uri = f"mongodb://127.0.0.1:{port}/lattice_replay?directConnection=true"
            with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
                check(client.admin.command("serverStatus")["pid"] == proc.pid,
                      "Local process identity differs")
                collection = client.get_default_database().get_collection(
                    a.COLLECTION, write_concern=WriteConcern(w="majority", j=True))
                yield uri, collection, client.server_info()["version"]
        finally:
            if proc.poll() is None:
                proc.kill() if abrupt else proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            check(proc.returncode == (-9 if abrupt else 0), "Unexpected server exit")


def command(uri, *args, failure=None):
    result = cli(*args, uri=uri)
    check(uri.encode() not in result.stdout + result.stderr, "Connection data in output")
    if failure is None:
        check(result.returncode == 0 and not result.stderr,
              f"Unexpected status from {args[0]}: {result.returncode}")
        return json.loads(result.stdout)
    check(result.returncode == (3 if failure == "conflict" else 2), "Unexpected failure status")
    check(json.loads(result.stderr)["error"]["code"] == failure, "Wrong error code")


def export(path):
    result = subprocess.run([sys.executable, "-B", "lattice", "--db", path, "export"],
                            cwd=ROOT, capture_output=True, check=True, timeout=30)
    return result.stdout


def conflict_wave(collection):
    gate = Barrier(4)

    def contender(label):
        item = a.snapshot("race", dict(fixture(), name=label))
        gate.wait(timeout=10)
        try:
            return a.insert(collection, item)["state"]
        except Fault as exc:
            return exc.code

    with ThreadPoolExecutor(4) as pool:
        outcomes = sorted(pool.map(contender, ["A", "B", "A", "B"]))
    check(outcomes == ["conflict", "conflict", "stored", "unchanged"], "Race outcomes")
    check(collection.count_documents({"archive": "race"}) == 1, "Duplicate generation")
    observed = a.unpack(a.fetch(collection, "race", 1))
    check(observed["name"] in ("A", "B"), "Unexpected winner")
    return outcomes


def lost_reply(collection):
    # Fail between the real acknowledged insert and the adapter's readback.
    original = collection.insert_one

    def drop(item):
        check(original(item).acknowledged, "Missing journaled insert response")
        raise AutoReconnect("simulated lost receipt")

    item = a.snapshot("lost", fixture())
    with patch.object(collection, "insert_one", side_effect=drop):
        try:
            a.insert(collection, item)
        except AutoReconnect:
            pass
        else:
            raise AssertionError("Expected an uncertain write")
    outcome = a.insert(collection, item)["state"]
    check(outcome == "unchanged", "Lost-ack retry was not idempotent")
    return outcome


def exercise(executable, folder):
    result = {"python": platform.python_version(), "pymongo": pymongo.version,
              "mongod_sha256": sha256(executable.read_bytes()).hexdigest()}
    source = folder / "sample.json"
    store = Store(source)
    doc = fixture()
    store.init(doc)
    body = export(source)
    check(body == encoded(doc), "Source export differs")
    offline = folder / "archive.bson"
    fresh = folder / "fresh.db"
    with private_server(executable, folder, abrupt=True) as (uri, collection, version):
        result["server"] = version
        one = command(uri, "pack", "field", source, offline)
        check(command(uri, "inspect", offline)["sha256"] == digest(doc), "Inspect differs")
        command(uri, "unpack", offline, fresh)
        check(export(fresh) == body, "BSON restore differs from original")
        check(command(uri, "upload", offline)["state"] == "stored", "Offline upload")
        check(command(uri, "archive", "field", fresh)["state"] == "unchanged", "Replay")
        for label in ("second", "third"):
            store.commit([{"op": "rename", "name": label}], store.read()["generation"])
            check(command(uri, "archive", "field", source)["state"] == "stored", "New generation")
        first = command(uri, "list", "field", "--limit", 2)
        second = command(uri, "list", "field", "--before", first["next_before"])
        result["listed_generations"] = [i["generation"] for i in first["items"] + second["items"]]
        check(result["listed_generations"] == [3, 2, 1] and second["next_before"] is None,
              "Pagination gap")
        command(uri, "restore", "field", 99, fresh, failure="missing")
        command(uri, "restore", "field", 1, fresh, failure="conflict")
        wrong = folder / "wrong.json"
        command(uri, "restore", "field", 1, wrong, "--sha256", "0"*64, failure="conflict")
        check(not wrong.exists(), "Wrong digest published")
        result["conflicting_writers"] = conflict_wave(collection)
        result["lost_reply_retry"] = lost_reply(collection)
        damaged = dict(a.snapshot("bad", doc), sha256="0"*64)
        collection.insert_one(damaged)
        command(uri, "restore", "bad", 1, wrong, failure="damaged")
        check(not wrong.exists(), "Damaged snapshot published")
        large = a.snapshot("full", full_snapshot("full"))
        result["bson_bytes"] = len(BSON.encode(large))
        result["payload_bytes"] = large["bytes"]
        check(result["bson_bytes"] == a.MAX_BSON, "BSON capacity fixture")
        check(a.insert(collection, large)["state"] == "stored", "Exact capacity rejected")
        result["source_sha256"] = one["sha256"]
    # The first mongod was killed after acknowledgments. Start a new process with
    # the same disposable data directory to exercise WiredTiger journal recovery.
    with private_server(executable, folder) as (uri, collection, _):
        check(a.fetch(collection, "full", 1) == large, "Largest snapshot lost on restart")
        check(a.fetch(collection, "lost", 1)["payload"] == body, "Retried snapshot lost")
        check(collection.count_documents({}) == 7, "Unexpected recovered count")
        for ext in ("json", "sqlite"):
            destination = folder / ("restored." + ext)
            command(uri, "restore", "field", 1, destination, "--sha256", one["sha256"])
            check(export(destination) == body, "Restored export differs")
        result["post_kill_exact_restores"] = ["json", "sqlite"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mongod", type=Path, required=True, help="Local mongod executable")
    binary = parser.parse_args().mongod.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lattice-mongo-") as root:
        print(json.dumps(exercise(binary, Path(root)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

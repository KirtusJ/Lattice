"""Reproduce a closed-file restore between the actual CLI's read and commit.

Only private temporary files are touched. The input pipe gives the test
a rendezvous after the CLI's initial read. No application code is mocked.
"""
import errno
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def wait_reader(path, child):
    end = time.monotonic() + 12
    while time.monotonic() < end and child.poll() is None:
        try:
            return os.open(path, os.O_WRONLY | os.O_NONBLOCK)
        except OSError as exc:
            if exc.errno != errno.ENXIO:
                raise
            time.sleep(.01)
    raise RuntimeError("CLI did not reach its data read")


def run(tmp, ext):
    def cli(name, *args):
        return subprocess.check_output(["./lattice", "--db", name, *args], timeout=12)

    path = tmp / ("live."+ext)
    restored = tmp / ("replacement."+ext)
    for name, title in ((path, "East"), (restored, "West")):
        cli(name, "init", "Survey")
        cli(name, "create", "site", title)
    before = cli(restored, "export")
    gate = tmp / ("data-"+ext)
    os.mkfifo(gate, 0o600)
    args = ["./lattice", "--db", path, "revise", "site", "--data", "@"+str(gate)]
    with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            with os.fdopen(wait_reader(gate, child), "wb") as writer:
                os.replace(restored, path)
                writer.write(b'{"body":"Draft for East"}')
            output, error = child.communicate(timeout=12)
        finally:
            if child.poll() is None:
                child.kill()
    after = cli(path, "export")
    latest = json.loads(after)["revisions"][-1]
    print(ext, "exit", child.returncode, "intact", before == after, "title", latest["title"], "body", repr(latest["body"]))
    return child.returncode == 3 and not output and json.loads(error)["field"] == "snapshot" and before == after


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        checks = [run(Path(root), ext) for ext in ("sqlite", "json")]
        assert all(checks), "an old edit reached a different opening"

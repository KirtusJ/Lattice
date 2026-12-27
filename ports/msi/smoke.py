"""Exercise only the installed copy with a system-only PATH and disposable data."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
import urllib.request


def smoke(app, tmp):
    py = app / "python/python.exe"
    env = dict(os.environ, PATH=str(Path(os.environ["SystemRoot"]) / "System32"),
               PYTHONHOME="X:/missing", PYTHONPATH="X:/missing", LOCALAPPDATA=str(tmp),
               LATTICE_DB="", XDG_DATA_HOME="")
    def run(*args):
        return subprocess.check_output([py, *args], env=env, cwd=tmp, timeout=60)

    paths = json.loads(run("-c", "import json,sys; print(json.dumps(sys.path))"))
    if not all(Path(p).is_relative_to(app) for p in paths):
        raise RuntimeError(paths)
    exe = app / "lattice"
    for ext in ("json", "sqlite"):
        db = tmp / ("Work 记录." + ext)
        args = [exe, "--db", db]
        run(*args, "init", "--sample", "first-light")
        if len(json.loads(run(*args, "trace", "send"))) != 3:
            raise RuntimeError("Expected the booking and proof")
        run(*args, "rename", "A changed opening")
        run(*args, "verify")
        if json.loads(run(*args, "export"))["generation"] != 2:
            raise RuntimeError("Lost change")
    run("-B", "-c", "from core.sample import SAMPLE_NAMES,sample; [sample(k) for k in SAMPLE_NAMES]")
    with subprocess.Popen([py, exe, "serve", "--port", "0", "--announce"], env=env, cwd=tmp,
                          stdout=subprocess.PIPE) as p:
        try:
            url = json.loads(p.stdout.readline())["url"]
            with urllib.request.urlopen(url, timeout=10) as r:
                if b"</html>" not in r.read():
                    raise RuntimeError("Incomplete workbench")
        finally:
            p.terminate()
            p.wait(timeout=5)
    print("PASS isolated paths, all examples, both stores, native trace and loopback HTML")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "Programs/Lattice")
    with tempfile.TemporaryDirectory() as folder:
        smoke(parser.parse_args().app.resolve(), Path(folder))

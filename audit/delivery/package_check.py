"""Exercise the checked MSI in a disposable administrative image on Windows."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TESTS = ("first_light", "judgments", "storage", "revision_integrity", "review_context", "time_judgments")


def check(tmp, browser):
    dist = ROOT / "downloads"
    digest, name = (dist / "SHA256SUMS").read_text("ascii").split()
    msi = dist / name
    if sha256(msi.read_bytes()).hexdigest() != digest:
        raise SystemExit("Installer differs from the download manifest")
    # An administrative image extracts files without registering an installed product.
    dest = tmp / "Administrative image"
    installer = Path(os.environ["SystemRoot"]) / "System32/msiexec.exe"
    # msiexec requires the quotes after the equals sign for paths with spaces.
    subprocess.run(f'"{installer}" /a "{msi}" /qn /norestart TARGETDIR="{dest}"',
                   executable=installer, check=True)
    app = dest / "Programs/Lattice"
    py = app / "python/python.exe"
    env = dict(os.environ, PATH=str(Path(os.environ["SystemRoot"]) / "System32"),
               PYTHONHOME="X:/missing", PYTHONPATH="X:/missing", LOCALAPPDATA=str(tmp))
    subprocess.run([sys.executable, ROOT / "ports/msi/smoke.py", "--app", app], check=True)
    subprocess.run([py, "-B", "-c", """
from pathlib import Path
import ctypes, sqlite3, ssl, sys
app = Path(sys.executable).parents[1]
lib = ctypes.CDLL(str(app / 'backend/build/lattice.dll'))
handle = ctypes.windll.kernel32.GetModuleHandleW
handle.restype = ctypes.c_void_p
for name in ('lattice.dll', 'python315.dll', 'vcruntime140.dll', 'sqlite3.dll', 'libssl-3.dll', 'libcrypto-3.dll'):
    h = handle(name)
    path = ctypes.create_unicode_buffer(4096)
    if not h or not ctypes.windll.kernel32.GetModuleFileNameW(ctypes.c_void_p(h), path, len(path)):
        raise RuntimeError(name)
    print(Path(path.value).relative_to(app))
"""], cwd=tmp, env=env, check=True)
    if browser:
        subprocess.run([sys.executable, ROOT / "test/browser.py", "-v"], cwd=ROOT,
                       env=dict(os.environ, LATTICE_MSI_ROOT=str(app)), check=True)
    # Spawned storage workers must be able to import their test modules.
    modules = ["test_" + s for s in TESTS]
    for file in [m + ".py" for m in modules] + ["time_judgments.json"]:
        shutil.copyfile(ROOT / "test" / file, app / file)
    subprocess.run([py, "-B", "-m", "unittest", "-v", *modules], cwd=tmp, env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true", help="Also run the Playwright suite")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Requires Windows Installer")
    with tempfile.TemporaryDirectory() as folder:
        check(Path(folder), args.browser)

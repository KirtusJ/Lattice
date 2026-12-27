"""Build the native Windows workbench from checked sources and a pinned runtime."""
import argparse
from hashlib import sha256
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BACK = ROOT / "backend"
PIN = "32e42db79d6a222f8ee434e8cf417022855d6b6c"
RUNTIME = "05aeed9d3b72d90c73aeddfd677cf3e65db0643dcdb33613cab6ffabb36ac270"
PROGRAMS = {
    **{s: f"frontend/layout/{s}.txt" for s in ("layout", "volume", "field")},
    **{s: f"frontend/{s}.txt" for s in ("report", "time", "atlas", "regions", "view")},
    "depth": "taylor/Hops.hn",
}


def check(data, digest, name):
    if sha256(data).hexdigest() != digest:
        raise SystemExit(f"Checksum mismatch for {name}")


def build(llvm, runtime):
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64") or sys.maxsize < 2**32:
        raise SystemExit("Use Windows x64 Python. On Linux x86-64 run make all.")
    clang = llvm / "clang.exe"
    lld = llvm / "lld-link.exe"
    linker = [lld] if lld.is_file() else [llvm / "lld.exe", "-flavor", "link"]
    if not clang.is_file() or not linker[0].is_file():
        raise SystemExit("Install LLVM with Clang and LLD, then pass --llvm PATH_TO_BIN.")
    for line in (BACK / "checked/SHA256SUMS").read_text("ascii").splitlines():
        digest, name = line.split()
        check((BACK / name).read_bytes(), digest, name)

    ui = ROOT / "build"
    native = BACK / "build"
    ui.mkdir(exist_ok=True)
    native.mkdir(exist_ok=True)
    if runtime is None and (ui / "humboldt.exe").exists():
        runtime = ui / "humboldt.exe"
    if runtime is None:
        url = f"https://raw.githubusercontent.com/KirtusJ/Humboldt/{PIN}/humboldt.exe"
        print("Fetching pinned Humboldt runtime from", url)
        with urllib.request.urlopen(url, timeout=40) as response:
            data = response.read(8 << 20)
    else:
        data = runtime.read_bytes()
    check(data, RUNTIME, "humboldt.exe")

    with tempfile.TemporaryDirectory(dir=ui) as temp:
        stage = Path(temp)
        def run(*args):
            subprocess.run(args, cwd=stage, check=True)

        objects = []
        for module in ("graph", "lattice", "route"):
            # COFF has no ELF stack note. Keep the instruction streams unchanged.
            source = (BACK / "checked" / (module + ".s")).read_text("ascii")
            source = source.removesuffix('.section .note.GNU-stack,"",%progbits' + '\n')
            (stage / (module + ".s")).write_bytes(source.encode("ascii"))
            objects.append(module + ".obj")
            run(clang, "-c", module + ".s", "-o", objects[-1])
        run(clang, "-O2", "-c", BACK / "windows.c", "-o", "windows.obj")
        exports = [line.split()[1] for f in stage.glob("*.s")
                   for line in f.read_text("ascii").splitlines() if line.startswith(".globl ")]
        run(*linker, "/dll", "/noentry", "/nodefaultlib", "/out:lattice.dll",
            "windows.obj", *objects, *("/export:" + name for name in exports))
        run(sys.executable, BACK / "qa/identity.py", "lattice.dll")

        h = stage / "humboldt.exe"
        h.write_bytes(data)
        for name, file in PROGRAMS.items():
            run(h, "make", ROOT / file, "--output", name + ".hb")
        for f in stage.glob("*.hb"):
            f.replace(ui / f.name)
        h.replace(ui / h.name)
        (stage / "lattice.dll").replace(native / "lattice.dll")
    print("Ready. Run python lattice serve --open")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llvm", type=Path, default=Path(shutil.which("clang.exe") or
                        r"C:\Program Files\LLVM\bin\clang.exe").parent)
    parser.add_argument("--runtime", type=Path, help="Local pinned Humboldt executable for offline builds")
    args = parser.parse_args()
    build(args.llvm.resolve(), args.runtime)

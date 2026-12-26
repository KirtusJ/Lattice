"""Compare the seven exported function bodies with Canary's exact .byte streams."""
import ctypes
from pathlib import Path
import sys


def bodies(source):
    name = None
    code = bytearray()
    for line in source.read_text(encoding="ascii").splitlines():
        if line.startswith(".globl "):
            if name:
                yield name, bytes(code)
            name = line.split()[1]
            code = bytearray()
        elif line.startswith(".byte "):
            if name is None:
                raise ValueError(f"Bytes before first symbol in {source}")
            code.extend(map(int, line[6:].split(",")))
        elif line in (".text", ".p2align 6", '.section .note.GNU-stack,"",%progbits',
                      f"{name}:"):
            continue
        else:
            raise ValueError(f"Unexpected directive in {source}: {line}")
    if name:
        yield name, bytes(code)


def compare(library):
    native = ctypes.CDLL(str(Path(library).resolve()))
    expected = {"canary_links", "canary_reach", "lattice_degrees", "lattice_pins",
                "lattice_finish", "lattice_cycles", "lattice_path"}
    total = 0
    for source in ("graph.s", "lattice.s", "route.s"):
        for name, code in bodies(Path(__file__).resolve().parents[1] / "checked" / source):
            expected.remove(name)
            if not code or ctypes.string_at(getattr(native, name), len(code)) != code:
                raise RuntimeError(f"Linked code differs for {name}")
            total += len(code)
    if expected:
        raise RuntimeError(f"Missing {expected}")
    print(f"Matched {total} native code bytes across seven functions")


if __name__ == "__main__":
    compare(sys.argv[1])

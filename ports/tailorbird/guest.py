"""Run the unmodified reader under the Tailorbird compiler, translator and receiver."""
from pathlib import Path
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIRD = "de30a906f7a8c10b287fd8694709ee9cd7250bb7"


def run(args):
    h = ROOT / "build" / ("humboldt.exe" if os.name == "nt" else "humboldt")
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
        base = Path(tmp).resolve()
        source = args.source.resolve()
        if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source).decode().strip() != BIRD:
            raise SystemExit("Use Tailorbird OS at " + BIRD)
        subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=source, check=True)

        def cli(*words):
            return subprocess.check_output([sys.executable, ROOT / "lattice", "--db", base / "bell.json", *words])
        cli("init", "--sample", "observatory")
        cli("bird-pack", "paper", base / "review.txt")
        # The release console list includes an operator-supplied model file.
        # Omit it entirely. This experiment needs neither a model nor networking.
        config = (source / "console.list").read_text("utf-8").splitlines()
        config = [row for row in config if not row.startswith("file new/settings/models ")]
        for row in config:
            parts = row.split()
            if not parts or parts[0] not in ("file", "hall", "program", "tool"):
                continue
            item = Path(parts[2])
            if item.is_absolute() or ".." in item.parts:
                raise ValueError(row)
            (base/item).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source/item, base/item)
        (base / "hall").mkdir(exist_ok=True)
        for name in ("hall.s", "hall.ld"):
            shutil.copyfile(source / "hall" / name, base / "hall" / name)
        shutil.copyfile(HERE / "GuestTest.txt", base / "programs/console.txt")
        shutil.copyfile(HERE / "Lattice.txt", base / "reader.txt")
        config.extend(["file new/programs/Lattice.txt reader.txt", "file new/notes/review.txt review.txt"])
        (base / "test.list").write_bytes(("\n".join(config) + "\n").encode())
        out = base / "test.img"
        subprocess.run([h, "run", source / "build.txt", "test.list", "--read", ".", "--allow",
                        "programs", "--allow", "log", "--memory", "1800000000",
                        "--steps", "1000000000000", "--output", out], cwd=base, check=True)
        shutil.copyfile(args.vars, base / "vars.fd")
        shutil.copyfile(args.code, base / "code.fd")
        cmd = [args.qemu, "-machine", "q35", "-cpu", "max", "-m", "1024", "-smp", "2",
               "-drive", "if=pflash,format=raw,readonly=on,file=code.fd",
               "-drive", "if=pflash,format=raw,file=vars.fd", "-display", "none",
               "-serial", "file:serial.log", "-monitor", "none", "-nic", "none", "-no-reboot",
               "-drive", "file=test.img,format=raw,if=none,id=d0,snapshot=on",
               "-device", "virtio-blk-pci,drive=d0,bootindex=0"]
        try:
            subprocess.run(cmd, cwd=base, timeout=125, check=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        finally:
            if (base / "serial.log").exists():
                log = (base / "serial.log").read_bytes().replace(b"\r\n", b"\n")
                print(log[-2600:].decode("utf8", "replace"))
        cases = re.findall(rb"BEGIN (\w+)\n(.*?)END (\d+) (\d+)\n", log, re.S)
        assert b"LATTICE TEST END" in log and len(cases) == 8
        sheet = (base / "review.txt").read_bytes()
        assert sheet == (HERE / "review.txt").read_bytes()
        commands = [("list",), ("issues",), ("show", "cal@1"), ("trace", "paper@1"),
                    ("impact", "cal@1"), ("note", "cal@1", "Recheck the zero mark"),
                    ("list",), ("show", "unknown@1")]
        for i, (action, text, stop, result) in enumerate(cases):
            control = subprocess.run([h, "run", HERE / "Lattice.txt", "-",
                                      *("=" + arg for arg in commands[i])],
                                     input=sheet[:-1] if i == 6 else sheet, capture_output=True, timeout=30)
            assert action == commands[i][0].encode() and control.stdout == text, action
            assert control.returncode == int(result), action
            assert stop == b"0" and int(result) == int(i >= 6), (action, stop, result)
        assert b"unsettled" in cases[1][1] and b"Zero check" in cases[2][1]
        assert b"2  cal@1" in cases[3][1] and b"2  paper@1" in cases[4][1]
        (base / "note.txt").write_bytes(cases[5][1])
        cli("bird-note", base / "note.txt", "reading", "Recheck", base / "changes.json")
        cli("apply", base / "changes.json")
        assert b"Recheck the zero mark" in cli("show", "reading")
        print("PASS 8 guest cases and note return", hashlib.sha256((base/"review.txt").read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("source", "code", "vars", "scratch"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--qemu", default="qemu-system-x86_64")
    run(parser.parse_args())

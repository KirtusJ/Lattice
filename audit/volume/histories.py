"""Reuse the frozen predictor and runner, extending only the application manifest.

This stream is separate from the RC3 holdout. The wrapper digest identifies
the import adapter, the runner digest still identifies the original four files.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "audit/histories"))
import replay


def main():
    p = ArgumentParser()
    p.add_argument("--seed", type=int, default=202612261119)
    p.add_argument("--cases", type=int, default=64)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--app", type=Path, default=ROOT)
    args = p.parse_args()
    if args.cases < 1 or args.start < 0:
        p.error("Choose a positive case count and nonnegative index")
    args.seconds = None
    args.steps = replay.FROZEN["steps"]
    extra = ["core/temporal.py", "core/review.py"]
    replay.FILES.extend(extra)
    replay.log("adapter", extra=extra, sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    with TemporaryDirectory(prefix="volume-history-") as folder:
        replay.copy_app(args.app.resolve(), Path(folder))
        args.app = Path(folder)
        sys.path.insert(0, folder)
        from core.document import Fault
        from core.query import query
        from core.storage import Store
        from core.handoff import check_packet
        replay.Fault, replay.query, replay.Store, replay.check_packet = Fault, query, Store, check_packet
        return replay.run(args)


if __name__ == "__main__":
    sys.exit(main())

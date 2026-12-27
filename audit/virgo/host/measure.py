"""One small in-process edit batch. Run from the repo root with python3 -m."""
import gc
from statistics import median
import tracemalloc
from unittest.mock import patch

from core import document
from core.workspace import apply


def main():
    stamp = "2026-01-01T00:00:00Z"
    start, _ = apply(document.blank("Notes"), [
        dict(op="create", id="a", title="Draft", body="🪐" * 256),
        dict(op="lock", name="Start")], 0, lambda: stamp)
    edits = [dict(op="revise", id="a", title=f"Edit {i}") for i in range(12)]
    before = document.encoded([start, edits])

    def run():
        ticks = 0

        def clock():
            nonlocal ticks
            ticks += 1
            return stamp

        try:
            apply(start, edits, 1, clock)
        except document.Fault as exc:
            assert exc.detail() == dict(code="invalid", field="", message="Document exceeds 16 MiB")
            return ticks
        raise AssertionError("Expected size fault")

    with patch.object(document, "MAX_BYTES", 4096):
        expected = run()
        peaks = []
        for _ in range(7):
            gc.collect()
            tracemalloc.start()
            try:
                ticks = run()
                peaks.append(tracemalloc.get_traced_memory()[1])
            finally:
                tracemalloc.stop()
            assert ticks == expected and document.encoded([start, edits]) == before
    print(f"{expected} clock calls, peak traced bytes {peaks}, median {median(peaks)}")


if __name__ == "__main__":
    main()

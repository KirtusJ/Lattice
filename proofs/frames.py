"""Regenerate concrete link checks from a small public CLI example."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from core.document import loads, validate
from core.storage import Store
from core.web import Workspace


def frames():
    source = validate(loads((ROOT / "examples/Coast.json").read_bytes()))
    statements = ["import Frame", "open Lattice.Frame"]
    with TemporaryDirectory() as tmp:
        store = Store(Path(tmp) / "example.sqlite")
        store.init(source)
        ws = Workspace(store)
        for lock, selection in [(None, source), *((d["name"], d) for d in source["locks"])]:
            heads = selection["heads"]
            ids = {key: i for i, key in enumerate(sorted(heads))}
            expected = sorted((ids[k], v) for k, v in heads.items())
            # The diagram shows one arrow per selected endpoint pair.
            # Preserve exact historical pins only in the source model.
            pairs = sorted({((ids[r["id"]], r["version"]), (ids[e["to"]], heads[e["to"]]))
                            for r in source["revisions"] if heads.get(r["id"]) == r["version"]
                            for e in r["links"]})
            stack = [ws.handle(dict(action="region", lock=lock))]
            visited = set()
            observed = []
            while stack:
                frame = stack.pop()
                if frame["key"] in visited:
                    raise ValueError("Repeated section")
                visited.add(frame["key"])
                shown = [(ids[n["id"]], n["version"]) for n in frame["nodes"]]
                observed.extend(shown)
                drawn = sorted((shown[i], shown[j]) for i, j in frame["edges"])
                statements.append(f"example : localLinks {shown} {pairs} = {drawn} := by decide +kernel")
                for group in frame["groups"]:
                    stack.append(ws.handle(dict(action="region", key=group["key"], lock=lock,
                                                snapshot=frame["snapshot"])))
            statements.append(f"example : ({sorted(observed)} : List Revision) = {expected} := by decide +kernel")
    build = HERE / "build"
    (build / "SeenFrames.lean").write_text("\n".join(statements)+"\n", encoding="utf-8")
    # Keep the actual source and membership. Corrupt a nonempty arrow list.
    original = next(line for line in statements if "localLinks " in line and " = []" not in line)
    missing = original.split(" = ")[0]+" = [] := by decide +kernel"
    (build / "LostLink.lean").write_text("import Frame\nopen Lattice.Frame\n"+missing+"\n", encoding="utf-8")
    print(f"{len(statements)-2} frame and coverage statements")


if __name__ == "__main__":
    frames()

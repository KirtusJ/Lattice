"""Check fitted Glass Bay geometry on two engines. Works on a built archive via LATTICE_ROOT."""
import hashlib
import json
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(os.environ.get("LATTICE_ROOT", Path(__file__).resolve().parents[2])).resolve()
sys.path.insert(0, str(ROOT / "audit/mesh"))
import replay as mesh

SIZES = [
    (320, 568), (344, 882), (360, 640), (360, 800), (375, 667), (375, 812),
    (390, 844), (393, 852), (412, 915), (414, 896), (430, 932), (460, 920),
    (480, 800), (509, 850), (510, 850), (600, 800), (768, 1024), (1024, 768),
    (1280, 720), (1366, 768), (1440, 900), (1920, 1080)
]


def touches(page, doc, label):
    ok = 0
    for key in sorted(doc["heads"]):
        page.locator(f'[data-node="{key}"] .core').tap()
        page.locator("#aside").wait_for()
        selected = page.locator(".vertex.selected").get_attribute("data-node")
        mesh.check(f"{label} tap on {key} selected {selected}", key == selected)
        ok += int(key == selected)
        page.locator('[data-a="close"]').tap()
        page.locator("#aside").wait_for(state="hidden")
        page.locator("#cameraTools .ib[data-a=fit]").tap()
    return ok


def inspect(browser, url, doc):
    rows = {}
    for width, height in SIZES:
        label = f"{width}x{height}"
        with mesh.session(browser, url, label, (width, height)) as (page, _):
            row = mesh.inspect(page, label, doc, "camera", True)
            mesh.check(f"{label} target", row["minTargetPx"] >= 24)
            if width in (320, 390):
                row["correctTaps"] = touches(page, doc, label)
            rows[label] = row
            print(browser.version, label, row["labelHits"], row.get("correctTaps", "-"),
                  file=sys.stderr, flush=True)
    failures = mesh.FAILURES[:]
    mesh.FAILURES.clear()
    return dict(version=browser.version, results=rows, failures=failures)


if __name__ == "__main__":
    doc = json.loads((ROOT / "samples/glass-bay.json").read_text())
    result = {"mesh_sha256": hashlib.sha256((ROOT / "frontend/assets/mesh.js").read_bytes()).hexdigest()}
    with sync_playwright() as pw, mesh.server(doc) as (url, _):
        for engine in ("firefox", "chromium"):
            options = {} if engine == "firefox" else dict(
                executable_path=os.getenv("LATTICE_CHROMIUM"), args=mesh.ARGS)
            with getattr(pw, engine).launch(**options) as browser:
                result[engine] = inspect(browser, url, doc)
    print(json.dumps(result, indent=2))
    sys.exit(int(any(result[b]["failures"] for b in ("firefox", "chromium"))))

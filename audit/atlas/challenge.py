"""Run from a built Lattice checkout with Python Playwright.

python atlas_challenge.py [chromium|firefox|both]
The CLI generates temporary workspaces and offline HTML files.
Use LATTICE_CHROMIUM to select a system Chromium build if needed.
"""
from contextlib import contextmanager
from itertools import product
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright


APP = Path.cwd() / "lattice"
STAMP = "2026-12-26T06:10:50Z"


def point(key, xyz=(0, 0, 0), radius=.01, unit="u", title=None):
    metric = dict(type="lattice/metric/v1",
                  space="coordinates" if unit == "u" else "physical",
                  unit=unit, xyz=xyz, radius=radius, frame="Test XYZ",
                  source="Constructed example", measure="Radius", priority=50)
    return dict(id=key, version=1, parent=None, created=STAMP,
                title=title or key, kind="Target", role="Active", body="",
                author="Tester", facts={}, components=[metric], payload={},
                links=[], rules={"use": [], "avoid": []})


def cli(db, *args):
    return subprocess.run([sys.executable, str(APP), "--db", str(db), *args],
                          text=True, capture_output=True, timeout=30)


def emit(test, **values):
    print(json.dumps(dict(test=test, **values), sort_keys=True), flush=True)


def fixtures(folder):
    pages = {}
    ids = ["".join(t) for t in product(*[(c.upper(), c) for c in "testing"])]
    cases = {
        "case": [point(key, radius=None, title="Same") for key in ids],
        "physical": [point("A", unit="mm"), point("B", (3, 4, 12), unit="mm")],
        "depth": [point("A"), point("B", (0, 0, 100))],
        "outlier": [point("A"), point("B", (1, 0, 0)), point("C", (1e6, 0, 0), 1)],
        "aspect": [point("A"), point("B", (1, 0, 0)), point("C", (0, 100, 0))],
        "flight": [point("A", radius=.1), point("B", (100, 0, 0), .1)],
        "tiny": [point("A", radius=1e-310)],
        "mixed": [point("A"), point("B", unit="km")],
        "missing": [point("A"), point("Broken")],
    }
    del cases["missing"][1]["components"][0]["frame"]
    for i, off in enumerate((0, 1e12 - .125, -1e12 + .125)):
        cases[f"offset{i}"] = [point("A", (off, off, off), .0001),
                               point("B", (off + 2**-13, off, off), .0001)]
    for name, rows in cases.items():
        heads = {r["id"]: 1 for r in rows}
        data = dict(format="lattice/v1", name=name, generation=0, revisions=rows,
                    heads=heads, unsettled=["TESTING"] if name == "case" else [],
                    locks=[dict(name="Selected heads", heads=heads, created=STAMP,
                                unsettled=[])] if name == "physical" else [])
        src = folder / f"{name}.json"
        db = folder / f"{name}.db"
        out = folder / f"{name}.html"
        src.write_text(json.dumps(data), encoding="utf-8")
        installed = cli(db, "import", src)
        assert installed.returncode == 0, installed.stderr
        lock = ["--lock", "Selected heads"] if name == "physical" else []
        saved = cli(db, "atlas", *lock, "--output", out)
        if name in ("tiny", "mixed", "missing"):
            assert saved.returncode == 2 and not out.exists(), (name, saved)
            fault = json.loads(saved.stderr)
            assert fault["code"] == "invalid", fault
            if name == "missing":
                assert fault["field"] == "Broken/frame", fault
            emit(name, **fault)
        else:
            assert saved.returncode == 0, saved.stderr
            pages[name] = out.as_uri()
    initial = (folder / "physical.html").read_bytes()
    repeat = cli(folder / "physical.db", "atlas", "--output", folder / "physical.html")
    assert repeat.returncode == 3 and (folder / "physical.html").read_bytes() == initial
    emit("offline exports", accepted=len(pages), protected=True)
    return pages


@contextmanager
def local(folder, name):
    db = folder / f"{name}.db"
    snapshot = json.loads(cli(db, "summary").stdout).get("snapshot")
    if not snapshot:
        from hashlib import sha256
        raw = subprocess.check_output([sys.executable, str(APP), "--db", str(db),
                                       "export", "-"], timeout=20)
        snapshot = sha256(raw).hexdigest()
    host = subprocess.Popen([sys.executable, str(APP), "--db", str(db),
                             "serve", "--port", "0", "--announce"],
                            stdout=subprocess.PIPE, text=True)
    try:
        yield json.loads(host.stdout.readline())["url"] + "atlas?snapshot=", snapshot
    finally:
        host.terminate()
        host.wait(timeout=10)


def settle(page):
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")


def text(page, key):
    return page.locator("#" + key).inner_text()


def radius(page):
    actual = text(page, "actual")
    value = float(re.search(r"radius ([0-9.e,+-]+) px", actual)[1].replace(",", ""))
    assert math.isfinite(value) and value > 0, actual
    return value


def select(page, key, button="compare"):
    page.click("#" + button)
    page.fill("#query", key)
    page.press("#query", "Enter")
    settle(page)
    assert not page.locator("#box").is_visible()


@contextmanager
def scene(browser, url, motion=False):
    page = browser.new_page(viewport={"width": 1200, "height": 768},
                            reduced_motion="no-preference" if motion else "reduce")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(6000)
    try:
        page.goto(url)
        page.wait_for_function("document.getElementById('name').textContent !== 'Opening…'")
        settle(page)
        yield page
        assert not errors, errors
    finally:
        page.close()


def checks(browser, pages, folder):
    with local(folder, "missing") as (base, snapshot):
        for suffix, expected in [(snapshot, "Broken/frame"), ("0"*64, "Workspace changed")]:
            with scene(browser, base + suffix) as page:
                error = text(page, "error")
                assert expected in error and page.locator("button:enabled").count() == 0, error
                assert page.locator("#back").is_visible()
                emit("host rejected", message=error)
    with scene(browser, pages["case"]) as page:
        page.click("#next")
        page.keyboard.press("/")
        page.fill("#query", "testing")
        page.press("#query", "Enter")
        settle(page)
        assert text(page, "identity") == "testing · v1"
        select(page, "TESTING")
        target = text(page, "target")
        assert "testing" in target and "TESTING" in target and text(page, "distance") == "0 u"
        assert "No canon" in text(page, "secondWarning")
        page.uncheck("#markers")
        settle(page)
        assert text(page, "status").startswith("128 / 128"), text(page, "status")
        emit("case-sensitive exact ID", target=target, status=text(page, "status"))
    with scene(browser, pages["physical"]) as page:
        assert "mm" in text(page, "category") and "Lock" in text(page, "category")
        page.click("#two")
        select(page, "B")
        assert text(page, "distance") == "13 mm"
        bar = page.locator("#rule").bounding_box()["width"]
        measured = float(text(page, "scaleText").split()[0].replace(",", "")) * radius(page) / .01
        assert math.isclose(bar, measured, abs_tol=.04), (bar, measured)
        emit("XY view of 3D pair", distance=text(page, "distance"), ruler_px=bar,
             from_radius_px=round(measured, 4))
    radii = []
    for index in range(3):
        with scene(browser, pages[f"offset{index}"]) as page:
            page.click("#two")
            select(page, "B")
            assert float(page.locator("#distance").get_attribute("title").split()[0]) == 2**-13
            radii.append(radius(page))
    assert len(set(radii)) == 1, radii
    emit("translated frames", radii_px=radii)
    with scene(browser, pages["depth"]) as page:
        page.click("#two")
        select(page, "B")
        page.click("#three")
        page.click("#framePair")
        settle(page)
        assert text(page, "status").startswith("2 / 2"), text(page, "status")
        page.click("#overview")
        for _ in range(4):
            page.click("#minus")
        page.click("#two")
        settle(page)
        before = radius(page)
        assert text(page, "zoom") != "0×"
        page.click("#minus")
        settle(page)
        after = radius(page)
        assert after < before, (before, after)
        page.click("#three")
        page.click("#overview")
        page.locator("#map").focus()
        for _ in range(4):
            page.keyboard.press("ArrowDown")
        settle(page)
        orbit = radius(page)
        page.set_viewport_size({"width": 1201, "height": 768})
        settle(page)
        resized = radius(page)
        assert math.isclose(orbit, resized, rel_tol=.003), (orbit, resized)
        emit("depth, zoom out and one-pixel resize", zoom_out_px=[before, after],
             resize_px=[orbit, resized])
    with scene(browser, pages["outlier"]) as page:
        page.click("#two")
        select(page, "B")
        separation = radius(page) / .01
        assert 100 < separation < 850, separation
        emit("million-unit outlier", fitted_separation_px=separation)
    with scene(browser, pages["flight"], motion=True) as page:
        page.click("#closeup")
        page.wait_for_timeout(550)
        for key, button, w, count in [("B", "find", 1201, "1 / 2"), ("A", "compare", 1200, "2 / 2")]:
            select(page, key, button)
            page.set_viewport_size({"width": w, "height": 768})
            page.wait_for_timeout(550)
            settle(page)
            assert text(page, "identity") == "B · v1" and text(page, "status").startswith(count)
            emit("resize during " + button, status=text(page, "status"))
    with scene(browser, pages["flight"], motion=True) as page:
        page.click("#closeup")
        page.wait_for_timeout(550)
        select(page, "B", "find")
        page.click("#two")
        page.wait_for_timeout(550)
        settle(page)
        emit("switch to XY during find", identity=text(page, "identity"),
             status=text(page, "status"))
        assert text(page, "identity") == "B · v1"
        assert text(page, "status").startswith("1 / 2"), text(page, "status")
        assert page.locator("#two").get_attribute("aria-pressed") == "true"
    with scene(browser, pages["aspect"]) as page:
        page.click("#two")
        select(page, "B")
        page.set_viewport_size({"width": 360, "height": 840})
        settle(page)
        emit("pair after portrait resize", status=text(page, "status"))
        assert text(page, "status").startswith("2 / 3"), text(page, "status")


if __name__ == "__main__":
    if not __debug__ or not APP.is_file():
        raise SystemExit("Run without -O from a built checkout.")
    engine = sys.argv[1] if len(sys.argv) > 1 else "chromium"
    if engine not in ("chromium", "firefox", "both"):
        raise SystemExit("Choose chromium, firefox or both.")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="atlas-check-") as temp, sync_playwright() as pw:
        folder = Path(temp)
        pages = fixtures(folder)
        for name in (("chromium", "firefox") if engine == "both" else (engine,)):
            opts = {}
            if name == "chromium" and os.environ.get("LATTICE_CHROMIUM"):
                opts["executable_path"] = os.environ["LATTICE_CHROMIUM"]
            browser = getattr(pw, name).launch(**opts)
            try:
                emit("browser", engine=name, version=browser.version)
                checks(browser, pages, folder)
                emit("passed", engine=name)
            finally:
                browser.close()

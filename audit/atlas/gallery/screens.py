"""Capture the nine workbench, Regions and packet views used in the guides."""
import argparse
from base64 import b64decode
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "lattice"
VIEW = dict(width=1480, height=950)


@contextmanager
def page_at(browser, url):
    page = browser.new_page(viewport=VIEW, device_scale_factor=1, locale="en-US",
                            timezone_id="UTC", reduced_motion="reduce", color_scheme="light")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    try:
        page.goto(url)
        yield page
        if errors:
            raise RuntimeError(errors)
    finally:
        page.context.close()


@contextmanager
def server(browser, scratch, release, sample):
    regions = sample == "Coast"
    db = ROOT / "examples/Coast.json" if regions else scratch / f"{sample}.sqlite"
    command = [CLI, "--db", db]
    if not regions:
        args = [] if sample == "empty" else ["--sample", sample]
        subprocess.check_output([*command, "init", *args], cwd=ROOT, timeout=30)
    options = ["--regions-only", "--workers", "4"] if regions else []
    with subprocess.Popen([*command, "serve", "--port", "0", "--announce", *options],
                          cwd=ROOT, stdout=subprocess.PIPE, text=True) as proc:
        try:
            info = json.loads(proc.stdout.readline())
            mode = "regions-only" if regions else "workbench"
            if info["version"] != release or info["mode"] != mode:
                raise RuntimeError(info)
            with page_at(browser, info["url"]) as page:
                if not regions:
                    expect(page.locator("#boot")).to_be_hidden()
                    expect(page.locator("#local")).to_contain_text("SQLite · Local")
                page.evaluate("document.fonts.ready")
                yield page
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def capture(page, name):
    """Get a complete, stationary viewport directly from Chromium."""
    page.mouse.move(4, 4)
    page.evaluate("document.fonts.ready")
    session = page.context.new_cdp_session(page)
    params = {"format": "png"} if name.endswith(".png") else {"format": "webp", "quality": 100}
    previous = None
    try:
        for _ in range(8):
            page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
            data = b64decode(session.send("Page.captureScreenshot", params)["data"])
            if data == previous:
                return data
            previous = data
        raise RuntimeError(f"Viewport did not settle for {name}")
    finally:
        session.detach()


def collect(browser, scratch, release):
    images = {}

    def save(page, name):
        images[name] = capture(page, name)

    with server(browser, scratch, release, "Coast") as p:
        expect(p.locator("#total")).to_contain_text("24")
        items = p.locator("#items button")
        items.filter(has_text="Can we compare visits?").click()
        expect(p.locator("#caption")).to_have_text("Can we compare visits?")
        expect(p.locator("#status")).to_have_text("4 regions · 4 records here · 4 local links · 1 other pin")
        save(p, "regions-coast.webp")
        p.locator("#close").click()
        p.locator("#theme").click()
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        items.filter(has_text="Pacific coast").click()
        items.filter(has_text="Monterey Bay").click()
        expect(p.locator("#title")).to_have_text("Monterey Bay")
        expect(p.locator("#status")).to_contain_text("4 regions · 1 record here")
        p.locator("#d2").click()
        expect(p.locator("#d2")).to_have_attribute("aria-pressed", "true")
        save(p, "regions-bay.webp")

    with server(browser, scratch, release, "empty") as p:
        p.locator("[data-page=mesh]").click()
        expect(p.locator("#empty")).to_contain_text("Start a mesh")
        save(p, "empty-dark.webp")

    with server(browser, scratch, release, "strata") as p:
        info = p.locator("#fieldReadout")
        expect(p.locator(".phead h2")).to_have_text("Quartz arch exhibit")
        expect(info).to_contain_text("2318 / 2318")
        expect(info).to_contain_text("groups")
        save(p, "regions-field.webp")
        p.locator("#pinned [data-id=cu]").click()
        expect(p.locator(".phead h2")).to_have_text("Crown Rim")
        p.locator("#locate").click()
        for _ in range(2):
            p.locator("[data-a=plus]:visible").click()
        expect(info).not_to_contain_text("2318 / 2318")
        expect(info).to_have_attribute("data-excerpts", re.compile("^[1-8]$"))
        save(p, "strata-zoom.webp")

    with server(browser, scratch, release, "nine-knocks") as p:
        p.locator("[data-a=settings]:visible").click()
        p.locator("#modal [name=theme]").select_option("light")
        p.locator("#modal .primary").click()
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        p.locator("#exploreTime").click()
        expect(p.locator("#reelBody")).to_have_attribute("aria-busy", "false")
        p.locator("[data-axis=tick]").click()
        expect(p.locator("#frameName")).to_have_text("World tick 1")
        p.locator("#rememberFrame").click()
        p.locator("#frame").press("End")
        expect(p.locator("#frameName")).to_have_text("World tick 5")
        expect(p.locator("#deltaTitle")).to_have_text("+8 entered · −4 left · 0 changed")
        p.locator("#deltaTitle").click()
        expect(p.locator("#deltaBody")).to_contain_text("From World tick 1")
        p.locator("#reelList").select_option("vote")
        expect(p.locator("#frameText [data-open=vote]")).to_be_visible()
        save(p, "delta.webp")

    with server(browser, scratch, release, "archipelago") as p:
        expect(p.locator(".phead h2")).to_have_text("Moonwake regatta")
        p.locator("#exploreTime").click()
        expect(p.locator("#frameName")).to_have_text("World tick 15")
        expect(p.locator("#frameCount")).to_have_text("196 records · 366 links · 1 outside")
        expect(p.locator("#frameText [data-open=moonwake]")).to_be_visible()
        save(p, "archipelago-time.webp")
        p.locator("#leaveTime").click()
        p.locator("#pinned [data-id=lamp-plan]").click()
        expect(p.locator(".phead h2")).to_have_text("Lights for the skiffs")
        p.locator("[data-a=repair]:visible").click()
        expect(p.locator(".pinDiff")).to_contain_text("brass")
        expect(p.locator(".pinDiff")).to_contain_text("18")
        save(p, "compare.webp")

    command = [CLI, "--db", ROOT / "samples/observatory.json"]
    packet = ROOT / "docs/example/third-bell.packet.json"
    if subprocess.check_output([*command, "packet", "paper"], cwd=ROOT, timeout=30) != packet.read_bytes():
        raise RuntimeError(f"Packet differs from {packet}")
    report = ROOT / "docs/example/third-bell.html"
    rebuilt = scratch / report.name
    subprocess.check_output([*command, "report", packet, rebuilt], cwd=ROOT, timeout=30)
    if rebuilt.read_bytes() != report.read_bytes():
        raise RuntimeError(f"Rebuild {report} with this release before capture")
    with page_at(browser, report.as_uri()) as p:
        expect(p.locator(".exact-map .point")).to_have_count(8)
        expect(p.locator(".exact-map .flagged")).to_contain_text("Zero check")
        expect(p.locator(".exact-map")).to_be_in_viewport(ratio=1)
        save(p, "citations.png")
    return images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True, type=Path, help="Output directory")
    out = parser.parse_args().capture
    expect.set_options(timeout=15000)
    release = subprocess.check_output([CLI, "--version"], cwd=ROOT, text=True).strip()
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        # Avoid partial repaints of the rounded World control after switching themes.
        browser = pw.chromium.launch(
            executable_path=os.environ.get("LATTICE_CHROMIUM"),
            args=["--disable-gpu", "--disable-dev-shm-usage", "--disable-partial-raster"])
        print("Lattice", release, "Playwright", version("playwright"), "Chromium", browser.version,
              file=sys.stderr)
        images = collect(browser, Path(tmp), release)
        browser.close()
    out.mkdir(parents=True, exist_ok=True)
    for name, data in images.items():
        (out / name).write_bytes(data)
        print(sha256(data).hexdigest(), name, sep="  ")


if __name__ == "__main__":
    main()

"""Run from a built checkout with Playwright, Chromium and Firefox installed."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from boundaries import BODY, LOCK, Store, blank, canon, host, model, sha
from audit.atlas.challenge import point


def generate(root, count):
    doc = blank("All")
    for i in range(count):
        key = f"G{i:04d}"
        doc["heads"][key] = 1
        xyz = (i % 64, i // 64, i % 5)
        doc["revisions"].append(point(key, xyz=xyz) | dict(body="🌑" * 800))
    source = root / f"Doc{count}.json"
    source.write_bytes(canon(doc))
    dest = root / f"Doc{count}.html"
    start = monotonic()
    reply = subprocess.check_output(["./lattice", "--db", source, "atlas", "--output", dest], timeout=60)
    elapsed = monotonic() - start
    receipt = json.loads(reply)
    assert receipt["points"] == count and receipt["snapshot"] == sha(doc)
    print(count, "input", source.stat().st_size, "output", dest.stat().st_size,
          "CLI wall seconds", round(elapsed, 3), flush=True)
    return dest


def offline(browser, count, file):
    p = browser.new_page(viewport=dict(width=1280, height=800), reduced_motion="reduce")
    errors, network = [], []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("request", lambda r: network.append(r.url) if r.url.startswith("http") else None)
    start = monotonic()
    p.goto(file.as_uri(), timeout=60000)
    p.wait_for_function("document.querySelector('#status').textContent.includes('centres')", timeout=30000)
    ready = monotonic()
    p.locator("#find").click()
    key = f"G{count - 1:04d}"
    p.locator("#query").fill(key)
    p.locator("#query").press("Enter")
    assert p.locator("#identity").text_content() == key + " · v1"
    assert p.locator("#title").text_content() == key
    assert p.locator("#body").text_content() == "🌑" * 800
    assert not errors and not network, (errors, network)
    print(browser.browser_type.name, browser.version, count, "wall seconds to first status",
          round(ready - start, 3), "then find last", round(monotonic() - ready, 3),
          "ID, title and body matched, no HTTP requests or page errors", flush=True)
    p.context.close()


def local(browser, folder):
    engine = browser.browser_type.name
    st = Store(folder / (engine + ".sqlite"))
    st.init(blank("Main"))
    with host(st) as (srv, _):
        historical = model("Historical title")
        key = srv.library.create(historical, "document")["key"]
        path = srv.library.get(key).store.path
        url = "http://" + srv.host + "/?space=" + key
        p = browser.new_page(viewport=dict(width=1280, height=900), reduced_motion="reduce")
        p.set_default_timeout(10000)
        p.goto(url)
        p.locator("#boot").wait_for(state="hidden")
        p.locator('button[data-page="locks"]').click()
        p.locator('[data-lock="0"]').click()
        p.locator('[data-a="live"]').wait_for(state="visible")
        p.locator('nav [data-a="atlas"]').click()
        expect(p.locator("#title")).to_have_text("Historical title")
        assert p.locator("#body").text_content() == BODY + "…"
        assert p.locator("#selection").text_content() == "Lock · " + LOCK
        previous = p.url
        params = parse_qs(urlsplit(previous).query)
        assert params == dict(space=[key], lock=[LOCK], snapshot=[sha(historical)])
        expect(p.locator("#back")).to_contain_text("Live")
        p.locator("#back").click()
        p.locator("#boot").wait_for(state="hidden")
        assert p.url == url and p.locator('[data-a="live"]').count() == 0
        assert p.locator('header [data-a="create"]').is_enabled()
        p.locator('nav [data-a="atlas"]').click()
        expect(p.locator("#title")).to_have_text("OMIT_NEW")
        assert p.locator("#selection").text_content() == "Selected heads"
        replacement = Store(folder / (engine + ".json"))
        replacement.init(model("Restored historical title"))
        replacement.path.replace(path)
        p.goto(previous)
        expect(p.locator("#error")).to_contain_text("changed")
        assert not p.locator("#title").text_content()
        print(engine, "secondary workspace, exact URL selection, clipped body, explicit Live link",
              "returned to editable view, restored stale bookmark refused", flush=True)
        p.context.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    with TemporaryDirectory() as temp, sync_playwright() as api:
        pages = {n: generate(Path(temp), n) for n in (106, 4096)}
        for engine in ("chromium", "firefox"):
            if engine == "chromium":
                client = api.chromium.launch(executable_path=os.environ.get("LATTICE_CHROMIUM"),
                                             args=["--disable-gpu", "--disable-dev-shm-usage"])
            else:
                client = api.firefox.launch()
            try:
                for n, path in pages.items():
                    offline(client, n, path)
                local(client, Path(temp))
            finally:
                client.close()

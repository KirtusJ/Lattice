"""Optional independent check of the ordinary GFM HTML in two offline browsers."""
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import quote, unquote

from playwright.sync_api import sync_playwright

from rendered import ROOT, guides

BASE = "https://guide.invalid/"


def observe(page, name, source):
    html = subprocess.check_output(["pandoc", "-f", "gfm", "-t", "html", "--wrap=none"],
                                   input=source, timeout=20).decode()
    page.set_content(f'<!doctype html><meta charset="utf-8"><base href="{BASE}{quote(name)}">' + html)
    images = page.locator("img").evaluate_all("""images => images.map(image => ({
        src: image.currentSrc, alt: image.alt, w: image.naturalWidth, h: image.naturalHeight,
        visible: image.checkVisibility({opacityProperty: true, visibilityProperty: true})
                 && image.getBoundingClientRect().width > 0 && image.getBoundingClientRect().height > 0
    }))""")
    rows = []
    for image in images:
        if not (image["src"].startswith(BASE) and image["visible"] and image["w"] and image["h"]):
            raise ValueError(f"{name}: hidden, external or undecoded image {image!r}")
        rows.append(dict(page=name, path=unquote(image["src"][len(BASE):]), alt=image["alt"]))
    return rows


def replay(root, expected):
    # Only serve approved local image bytes. Report any additional requests.
    allowed = {"brand/day.png", "brand/night.png"}
    for image in (root / "docs/screens").iterdir():
        if image.is_file() and not image.is_symlink():
            allowed.add(image.relative_to(root).as_posix())
    refused = []

    def route(request):
        url = request.request.url
        path = unquote(url[len(BASE):])
        if url.startswith(BASE) and path in allowed and request.request.resource_type == "image":
            request.fulfill(path=root / path)
        else:
            refused.append(url)
            request.abort()

    with sync_playwright() as pw:
        for engine in (pw.chromium, pw.firefox):
            binary = os.getenv("LATTICE_CHROMIUM") if engine == pw.chromium else None
            browser = engine.launch(executable_path=binary)
            page = browser.new_page(java_script_enabled=False, service_workers="block", color_scheme="light")
            page.route("**/*", route)
            rows = []
            for name in guides(root):
                source = (root / name).read_bytes()
                observed = observe(page, name, source)
                if name == "README.md":
                    if not observed or observed.pop(0)["path"] != "brand/day.png":
                        raise ValueError("Unexpected masthead in the light theme")
                rows.extend(observed)
            if rows != expected or refused:
                raise ValueError(f"Unexpected browser gallery {rows!r}, refused {refused!r}")
            print(engine.name, browser.version, len(rows), "decoded, visible screenshot occurrences")
            browser.close()


if __name__ == "__main__":
    replay(ROOT, json.loads(Path(__file__).with_name("expected.json").read_bytes()))

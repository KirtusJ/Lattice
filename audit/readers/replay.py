#!/usr/bin/env python3
"""Compare a cited revision with a following shortcut across passive refreshes."""
import argparse
import asyncio
from contextlib import AsyncExitStack
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from playwright.async_api import async_playwright

ROOT = Path(os.environ.get("LATTICE_ROOT", ".")).resolve()
BOOT = monotonic()
REFRESH_LIMIT = 12
DOWNLOAD_LIMIT = 10
TARGET = '#pinned [data-id="cal"]:not([data-version])'
PAYLOAD = '#panel [data-tab="2"]'
PHASES = ("unrelated", "choose-v1", "canon-on", "intervene",
          "choose-v2", "fork-v1", "canon-off", "restore-v2")


class Failure(Exception):
    pass


def require(ok, label):
    if not ok:
        raise Failure(label)


def log(event, **data):
    print(json.dumps(dict(event=event, utc=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                          elapsed_s=round(monotonic()-BOOT, 3), **data),
                     separators=(",", ":"), sort_keys=True), flush=True)


def check_download(raw, expected, snapshot, generation, head, canon):
    require(raw + b"\n" == expected, "packet bytes")
    packet = json.loads(raw)
    digest = packet.pop("sha256")
    canonical = json.dumps(packet, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    require(sha256(canonical).hexdigest() == digest, "packet checksum")
    require(packet["format"] == "lattice/packet/v1", "packet format")
    require(packet["generation"] == generation, "packet generation")
    require(packet["output"] == snapshot, "packet snapshot")
    require([(r["id"], r["version"]) for r in packet["inputs"]] == [("gauge", 1), ("obs", 1)],
            "packet closure")
    v = snapshot["version"]
    warnings = [] if v == head and canon else [
        dict(id="cal", head=head, version=v, noCanon=not canon)]
    require(packet["warnings"] == warnings, "packet warnings")
    require(packet["lock"] is None and packet["workspace"] == "Glassfin Observatory",
            "packet workspace")


def negative_controls(cited, selected, snapshot):
    """Exercise the oracle with local copies only, never substitute browser responses."""
    for bad, expected, generation, label in [
            (cited+b" ", cited, 1, "packet bytes"),
            (selected, selected, 1, "packet snapshot"),
            (cited, cited, 2, "packet generation")]:
        try:
            check_download(bad, expected+b"\n", snapshot, generation, 2, False)
        except Failure as exc:
            require(str(exc) == label, "wrong rejection")
        else:
            raise Failure("oracle failed to reject " + label)


class Store:
    def __init__(self, kind, directory):
        self.kind = kind
        self.db = Path(directory) / ("bell." + kind)
        self.g = 1
        self.head = self.newest = 2
        self.canon = False
        self.snapshots = {}
        self.errors = []
        self.readers = {}
        self.max_refresh = self.max_download = 0
        self.split = self.same = 0
        self.phase = "setup"

    async def cli(self, *args, raw=False):
        proc = await asyncio.create_subprocess_exec(
            "./lattice", "--db", self.db, *args, cwd=ROOT,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        try:
            data, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
        require(proc.returncode == 0, "CLI " + args[0])
        return data if raw else json.loads(data)

    async def start(self, stack, engines):
        result = await self.cli("init", "--sample", "observatory")
        require(result["generation"] == 1 and result["records"] == 8, "unexpected fixture")
        server = await asyncio.create_subprocess_exec(
            "./lattice", "--db", self.db, "serve", "--port", "0", cwd=ROOT,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        async def stop():
            if server.returncode is None:
                server.terminate()
                try:
                    await asyncio.wait_for(server.wait(), 4)
                except asyncio.TimeoutError:
                    server.kill()
                    await server.wait()
        stack.push_async_callback(stop)
        line = await asyncio.wait_for(server.stdout.readline(), 15)
        require(bool(line), "server unavailable")
        url = line.decode().split()[-1]
        require(re.fullmatch(r"http://127\.0\.0\.1:\d+/", url), "server address")
        for v, payload in [(1, {"offsetCm": 6}), (2, {"offsetCm": 8, "datumConfirmed": False})]:
            snapshot = await self.cli("show", "cal", "--version", str(v))
            require(snapshot["payload"] == payload and snapshot["version"] == v, "fixture cal")
            self.snapshots[v] = snapshot
        for role, name in zip(["cited", "following"], engines):
            context = await engines[name].new_context(
                viewport={"width": 1440, "height": 960}, reduced_motion="reduce", accept_downloads=True)
            stack.push_async_callback(context.close)
            page = await context.new_page()
            page.set_default_timeout(10000)
            self.readers[role] = (name, page)
            def error(event, role=role):
                if len(self.errors) < 5:
                    self.errors.append(role+" "+event)
            page.on("pageerror", lambda e, f=error: f("pageerror"))
            page.on("crash", lambda p, f=error: f("crash"))
            page.on("response", lambda r, f=error: f("HTTP "+str(r.status)) if r.status >= 400 else None)
            page.on("requestfailed", lambda r, f=error: f("request failed") if r.url.endswith("/api") else None)
            await page.goto(url)
            await page.locator("#boot").wait_for(state="hidden")
            await page.evaluate("""() => {
                window.readerVisible = !document.hidden;
                document.addEventListener('visibilitychange', () => {
                    if (document.hidden) window.readerVisible = false;
                });
            }""")
            if role == "cited":
                await page.locator('#pinned [data-id="paper"]').click()
                for title, key in [("The third bell", "level"), ("Corrected gauge height", "cal")]:
                    require(await page.locator(".phead h2").inner_text() == title, "citation title")
                    require(await page.locator(".phead .mono").inner_text() == "v1", "citation version")
                    await page.locator(f'#panel [data-relation="inputs"][data-id="{key}"][data-version="1"]').click()
            else:
                await page.locator(TARGET).click()
            await page.locator(PAYLOAD).click()
            await page.locator("#panel .details pre").wait_for()

    async def change(self, cycle):
        self.phase = PHASES[(cycle-1)%len(PHASES)]
        if self.phase in ("unrelated", "intervene"):
            args = ("revise", "staff", "--body", f"Staff maintenance observation {cycle}")
        elif self.phase in ("choose-v1", "choose-v2", "restore-v2"):
            self.head = 1 if self.phase == "choose-v1" else 2
            args = ("select", "cal", str(self.head))
        elif self.phase == "fork-v1":
            self.newest += 1
            self.head = self.newest
            data = dict(payload={"offsetCm": 100+cycle, "trial": cycle})
            args = ("revise", "cal", "--base", "1", "--data", json.dumps(data))
        else:
            self.canon = self.phase == "canon-on"
            args = ("canon", "cal", "yes" if self.canon else "no")
        receipt = await self.cli(*args, "--expected", str(self.g))
        committed = monotonic()
        self.g += 1
        require(receipt["generation"] == self.g, "write generation")
        if self.phase == "fork-v1":
            fork = await self.cli("show", "cal")
            require(fork == dict(self.snapshots[1], **data, version=self.head, parent=1,
                                 author="Local", created=fork["created"]), "fork identity")
            self.snapshots[self.head] = fork
        return committed

    async def observe(self, role, committed):
        name, page = self.readers[role]
        v = 1 if role == "cited" else self.head
        expected = self.snapshots[v]
        try:
            await page.wait_for_function("""g =>
                document.querySelector('#local .mono')?.textContent === g &&
                document.querySelector('#panel')?.getAttribute('aria-busy') === 'false'
                """, arg=f"g{self.g}", timeout=1000*REFRESH_LIMIT)
            refresh = monotonic()-committed
            require(refresh <= REFRESH_LIMIT, "refresh limit")
            require(await page.evaluate("window.readerVisible === true && !document.hidden"), "hidden or navigated")
            require(await page.locator("#panel").is_visible(), "hidden panel")
            require(await page.locator(".phead h2").inner_text() == "Zero check", "title")
            require(await page.locator(".phead .mono").inner_text() == f"v{v}", "panel revision")
            require(await page.locator(TARGET+" small").inner_text() == f"v{self.head}", "shortcut head")
            require(await page.locator(PAYLOAD).get_attribute("aria-pressed") == "true", "payload tab")
            require(await page.locator(".phead .warn").all_inner_texts() ==
                    ([] if self.canon else ["No current canon"]), "canon warning")
            require(await page.locator(".phead [data-a=openSelected]").all_inner_texts() ==
                    ([] if v == self.head else [f"Mesh uses v{self.head} · Open selected"]), "selection cue")
            pre = page.locator("#panel .details pre")
            require(await pre.is_visible(), "payload hidden")
            snapshot = json.loads(await pre.inner_text())
            require(snapshot == expected, "UI snapshot")
            download_start = monotonic()
            async with page.expect_download(timeout=1000*DOWNLOAD_LIMIT) as event:
                await page.locator("#panel .details [data-a=packet]").click()
            saved = await event.value
            path = await asyncio.wait_for(saved.path(), DOWNLOAD_LIMIT)
            raw = path.read_bytes()
            await saved.delete()
            delay = monotonic()-download_start
            require(delay <= DOWNLOAD_LIMIT, "download limit")
            require(saved.suggested_filename == f"cal-v{v}.packet.json", "filename")
            command = ["packet", "cal"]
            if role == "cited":
                command.extend(["--version", "1"])
            reference = await self.cli(*command, raw=True)
            check_download(raw, reference, expected, self.g, self.head, self.canon)
            self.max_download = max(self.max_download, delay)
            self.max_refresh = max(self.max_refresh, refresh)
            return raw, dict(engine=name, version=v, offset_cm=snapshot["payload"]["offsetCm"],
                             refresh_ms=round(refresh*1000), download_ms=round(delay*1000),
                             bytes=len(raw), sha256=sha256(raw).hexdigest())
        except Exception as exc:
            detail = str(exc) if isinstance(exc, Failure) else type(exc).__name__
            raise Failure(role + " " + detail) from None

    async def step(self, cycle, anchor):
        try:
            start = monotonic()
            committed = await self.change(cycle) if cycle else start
            (left, cited), (right, following) = await asyncio.gather(
                self.observe("cited", committed), self.observe("following", committed))
            require((left == right) == (self.head == 1), "paired packet equivalence")
            if not cycle:
                negative_controls(left, right, self.snapshots[1])
                log("controls", store=self.kind, rejected=["added byte", "wrong revision", "stale generation"])
            if self.head == 1:
                self.same += 1
            else:
                self.split += 1
            require(not self.errors, ",".join(self.errors))
            log("sample", store=self.kind, cycle=cycle, generation=self.g, phase=self.phase,
                head=self.head, canon=self.canon, cited=cited, following=following,
                started_s=round(start-anchor, 3), duration_s=round(monotonic()-start, 3))
        except Exception as exc:
            detail = str(exc) if isinstance(exc, Failure) else type(exc).__name__
            raise Failure(f"{self.kind} cycle {cycle} {self.phase} {detail}") from None

    async def finish(self):
        verified = await self.cli("verify")
        require(verified["ok"] and verified["generation"] == self.g, "final verify")
        for _, page in self.readers.values():
            require(await page.evaluate("window.readerVisible === true && !document.hidden"),
                    "hidden or navigated during final sample")
        require(not self.errors, ",".join(self.errors))
        return dict(store=self.kind, samples=self.split+self.same, generation=self.g, forks=self.newest-2,
                    identical_pairs=self.same, distinct_pairs=self.split, max_refresh_ms=round(1000*self.max_refresh),
                    max_download_ms=round(1000*self.max_download), revisions=verified["revisions"])


async def run(args):
    require(args.cycles > 0 and 0 < args.interval < 86400, "invalid schedule")
    require((ROOT/"build/view.hb").exists() and (ROOT/"lattice").is_file(), "build archive with make all")
    async with async_playwright() as api, AsyncExitStack() as stack:
        folder = stack.enter_context(TemporaryDirectory())
        chromium = await api.chromium.launch(executable_path=os.environ.get("LATTICE_CHROMIUM"),
                                             args=["--disable-gpu", "--disable-dev-shm-usage"])
        stack.push_async_callback(chromium.close)
        firefox = await api.firefox.launch()
        stack.push_async_callback(firefox.close)
        stores = [Store(kind, folder) for kind in (["sqlite","json"] if args.store == "both" else [args.store])]
        log("start", chromium=chromium.version, firefox=firefox.version, playwright=version("playwright"),
            cycles=args.cycles, interval_s=args.interval, stores=[x.kind for x in stores],
            python=sys.version.split()[0], replay_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
            refresh_limit_s=REFRESH_LIMIT, download_limit_s=DOWNLOAD_LIMIT)
        for store in stores:
            engines = {"chromium":chromium, "firefox":firefox}
            if store.kind == "json":
                engines = dict(reversed(list(engines.items())))
            await store.start(stack, engines)
        anchor = monotonic()
        for i in range(args.cycles+1):
            await asyncio.sleep(max(0, anchor+i*args.interval-monotonic()))
            results = await asyncio.gather(*(store.step(i,anchor) for store in stores), return_exceptions=True)
            for result in results:
                if isinstance(result, BaseException):
                    raise result
        summaries = [await store.finish() for store in stores]
        span = monotonic()-anchor
    log("pass", summaries=summaries, sample_span_s=round(span,3), downloads=2*len(stores)*(args.cycles+1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cycles", type=int, default=120)
    p.add_argument("--interval", type=float, default=20, help="seconds between scheduled writes")
    p.add_argument("--store", choices=("both", "json", "sqlite"), default="both")
    try:
        asyncio.run(run(p.parse_args()))
    except Exception as exc:
        log("fail", reason=str(exc) if isinstance(exc, Failure) else type(exc).__name__)
        raise SystemExit(1)

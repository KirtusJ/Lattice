"""Recheck selected host contracts and confirm deliberate faults trigger failures.

Requires make all. Run from the source tree with python3 -B
audit/adaptive/host_controls.py. Add --reader to exercise both offline engines.
Only the temporary fixtures receive writes.
"""

import argparse
import ast
from collections import OrderedDict
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core import storage, web
from core.document import blank, number
from demo import build
from test.test_field_residency import FieldResidency
from test.test_host_contracts import HostContracts
from test.test_ports import EXE, HELLO, READY, request, wire
from test.test_restored import WriterSnapshot


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def source_checks():
    counts = {}
    for folder in ("core", "demo", "proofs"):
        count = 0
        for path in (ROOT / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ("read_text", "write_text")):
                    count += 1
                    check(any(k.arg == "encoding" and isinstance(k.value, ast.Constant)
                              and k.value.value in ("utf8", "utf-8") for k in node.keywords),
                          f"Check encoding in {path.name} at {node.lineno}")
        counts[folder] = count
    print("Explicit UTF-8 read_text/write_text calls", counts)
    # A narrow regression probe for the six reported imports. This is not a linter.
    for module, names in (("query", {"slug", "get_version"}), ("render", {"Fault", "View"}),
                          ("web", {"os", "Path"})):
        tree = ast.parse((ROOT / "core" / (module + ".py")).read_text(encoding="utf-8"))
        imports = {alias.asname or alias.name for alias in ast.walk(tree) if isinstance(alias, ast.alias)}
        used = {item.id for item in ast.walk(tree) if isinstance(item, ast.Name)}
        check(not names & (imports - used), f"Review imported names in {module}")
    print("Six targeted import checks passed")


def mcp():
    with TemporaryDirectory() as tmp:
        store = storage.Store(Path(tmp) / "study.json")
        store.init(blank("Records"))
        env = dict(os.environ, LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0",
                   PYTHONIOENCODING="ascii")
        for version in ("2025-06-18", "2025-11-25"):
            hello = dict(HELLO, params=dict(HELLO["params"], protocolVersion=version))
            frames = (hello, READY, request(0, "resources/read", uri="lattice://workspace/unknown"),
                      request(1, "ping"))
            data = b"".join(wire(frame) + b"\n" for frame in frames)
            proc = subprocess.run([EXE, "--db", store.path, "mcp"], input=data, env=env, cwd=tmp,
                                  timeout=10, capture_output=True, check=True)
            init, missing, after = map(json.loads, proc.stdout.splitlines())
            check(init["result"]["protocolVersion"] == version, "Negotiated different version")
            check(missing["id"] == 0 and missing["error"]["code"] == -32002, "Missing URI")
            check(after == dict(jsonrpc="2.0", id=1, result={}) and not proc.stderr, "Ping recovery")
            print("MCP", version, "missing URI -32002 on ID 0, next ping passed")


def challenge(case, method, change, expected, fragment):
    for altered in (False, True):
        result = unittest.TestResult()
        if altered:
            with change:
                case(method).run(result)
        else:
            case(method).run(result)
        check(result.testsRun == 1 and not result.skipped and not result.errors, result.errors)
        check(len(result.failures) == (expected if altered else 0), result.failures)
        check(all(fragment in trace for _, trace in result.failures), result.failures)
    print(method, "clean pass, expected assertion failures under mutation", expected)


class StaleReplies(OrderedDict):
    def clear(self):
        pass


def coerced(value, field, minimum):
    if type(value) in (bool, float):
        return int(value)
    return number(value, field, minimum)


def sensitivity():
    challenge(HostContracts, "test_generation_is_a_json_integer",
              patch.object(web, "number", coerced), 9, "200 != 400")
    challenge(HostContracts, "test_license_text_cannot_close_or_rewrite_template",
              patch.object(build, "escape", lambda text, **kwargs: text), 1, "False is not true")
    challenge(WriterSnapshot, "test_replacement_before_write_lock",
              patch.object(storage, "_check_snapshot", lambda *args: None), 2, "Fault not raised")
    challenge(FieldResidency, "test_json_workspace_and_same_generation_restore",
              patch.object(web, "OrderedDict", StaleReplies), 1, "'b' != 'c'")
    challenge(FieldResidency, "test_wal_commit_invalidates_live_and_lock",
              patch.object(web, "OrderedDict", StaleReplies), 1, "2 != 3")
    challenge(FieldResidency, "test_concurrent_reads_reuse_bytes_and_direct_results_are_isolated",
              patch.object(web, "FIELD_REPLY_BUDGET", 0), 1, "(6, 6) != (1, 1)")


def reader():
    from playwright.sync_api import expect, sync_playwright

    sample = "\n<https://example.org> & &lt; </ScRiPt> </pre> {{DRIVER}} /icons.svg#x λ"
    with TemporaryDirectory() as tmp, sync_playwright() as api:
        with patch.object(build, "ROOT", Path(tmp)):
            (Path(tmp) / "LICENSE").write_text(sample, encoding="utf-8")
            html = build.build()
        target = Path(tmp) / "notices.html"
        target.write_text(html, encoding="utf-8")
        expected = "\n\n".join([sample] + [p.read_text(encoding="utf-8")
                                           for p in sorted(build.ASSETS.glob("LICENSE-*"))])
        for engine in ("chromium", "firefox"):
            kwargs = {"executable_path": os.environ.get("LATTICE_CHROMIUM")} if engine == "chromium" else {}
            browser = getattr(api, engine).launch(**kwargs)
            for fallback in (False, True):
                page = browser.new_page(offline=True)
                errors = []
                page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                if fallback:
                    page.add_init_script("window.DecompressionStream=undefined")
                page.goto(target.as_uri())
                if fallback:
                    expect(page.locator("#launch")).to_be_visible()
                    expect(page.locator("#launch")).to_contain_text("DecompressionStream")
                else:
                    expect(page.locator("#reelBody")).to_have_attribute("aria-busy", "false")
                check(page.locator("#creditText").text_content() == expected, "Notice changed")
                check(not errors, errors)
                print(engine, browser.version, "fallback", fallback, "notices", len(expected), "code points")
                page.close()
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", action="store_true")
    args = parser.parse_args()
    source_checks()
    mcp()
    sensitivity()
    if args.reader:
        reader()

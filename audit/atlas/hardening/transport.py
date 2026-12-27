"""Read every catalogue record over real stdio on both stores. Revise temporary copies only."""
import json
from pathlib import Path
import subprocess
import tempfile


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def message(number, method, **params):
    obj = dict(jsonrpc="2.0", method=method, params=params)
    if number is not None:
        obj["id"] = number
    return encode(obj) + b'\n'


def trial(folder, source, doc, driver):
    target = folder / ("Catalogue · Local Group." + driver)

    def cli(*args, data=b'', status=0):
        proc = subprocess.run(["./lattice", "--db", target, *args], input=data,
                              timeout=90, capture_output=True)
        assert proc.returncode == status, (proc.returncode, proc.stderr)
        return proc.stdout

    cli("import", source)
    assert cli("export") == encode(doc)
    records = {r['id']: r for r in doc['revisions'] if doc['heads'][r['id']] == r['version']}
    first = records['mw']
    lock = doc['locks'][0]['name']
    generation = doc['generation']
    request = bytearray(message("hello", "initialize", protocolVersion="2025-11-25",
                               clientInfo=dict(name="atlas-test", version="1"), capabilities={}))
    request.extend(message(None, "notifications/initialized"))
    for key in records:
        request.extend(message(key, "tools/call", name="lattice_show", arguments=dict(id=key)))
    replies = cli("mcp", data=request).split(b"\n")
    assert replies.pop() == b""
    assert json.loads(replies.pop(0))["id"] == "hello"
    for record, reply in zip(records.values(), replies, strict=True):
        msg = json.loads(reply)
        assert msg["id"] == record["id"]
        result = msg["result"]
        expected = encode(dict(generation=generation, value=record))
        assert encode(result["structuredContent"]) == expected
        assert result["content"][0]["text"].encode() == expected
    assert cli("export") == encode(doc)

    before = cli("packet", "mw")
    cli("check-packet", "-", "--against", data=before)
    cli("revise", "mw", "--body", "Disposable replay", "--expected", str(generation))
    cli("check-packet", "-", "--against", data=before, status=3)
    after = json.loads(cli("show", "mw"))
    assert after["version"] == first["version"] + 1
    assert after["body"] == "Disposable replay"
    assert encode(after["components"]) == encode(first["components"])
    assert encode(json.loads(cli("show", "mw", "--lock", lock))) == encode(first)
    assert json.loads(cli("verify"))["ok"]
    print(driver, len(records), "canonical structured and text records matched,",
          "independent temporary revision retained components and old lock, stale packet refused")


if __name__ == '__main__':
    source = Path("examples/Local-Group.json")
    original = source.read_bytes()
    with tempfile.TemporaryDirectory() as root:
        for driver in ("json", "sqlite"):
            trial(Path(root), source, json.loads(original), driver)
    assert source.read_bytes() == original

"""Offline client checks for the packet audit. Run through replay.py."""
import asyncio
from email.message import Message
from importlib.metadata import version
from io import BytesIO
import json
import os
import random
import struct
from types import SimpleNamespace

from core.storage import Store
from core.web import Handler, Library


def post(server, body):
    """Dispatch the actual API handler in memory. No listening socket."""
    request = object.__new__(Handler)
    request.server, request.path = server, "/api"
    request.rfile, request.headers = BytesIO(body.encode()), Message()
    fields = {"Host": server.host, "Origin": "http://" + server.host,
              "X-Lattice": server.token, "Content-Type": "application/json",
              "Content-Length": str(len(body.encode()))}
    for key, value in fields.items():
        request.headers[key] = value
    replies = []
    request.reply = lambda data, status=200: replies.append((status, data.decode()))
    request.do_POST()
    (status, text), = replies
    if status != 200:
        raise RuntimeError(text)
    return text


def browser(root, db, doc, cli, wire):
    from playwright.sync_api import sync_playwright
    protocol, april, chart, may = doc["revisions"]
    protocol.update(title="\ufeffUnits", body="\nα\r\nb\nc\0",
                    rules={"use": ["Mark"], "avoid": ["Filter\r\nold samples", "  Reject  "]},
                    payload={"ratio": 1.0, "negzero": -0.0, "reading": 1e-5, "note": "\0"})
    may["title"] = "May rainfall"
    doc["revisions"].append(dict(may, title="June rainfall", version=3, parent=2))
    doc["heads"]["rain"] = 3
    chart["links"].append(dict(chart["links"][0], version=2, type="compares"))
    cli(db, "import", "-", data=wire(doc))
    host = SimpleNamespace(host="fixture.invalid", token="fixture", library=Library(Store(db)))
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=os.environ.get("LATTICE_CHROMIUM"),
                                      args=["--disable-gpu", "--disable-dev-shm-usage"])
        page = browser.new_page(offline=True)
        page.set_default_timeout(5000)
        page.set_content('<dialog id="modal"></dialog>')
        page.expose_function("submitJSON", lambda body: post(host, body))
        source = (root / "frontend/assets/actions.js").read_text(encoding="utf-8")
        page.add_script_tag(type="module", content=source + "\nwindow.Actions=Actions;")
        # Supply the Actions host interface. Only the dialog and real adapter
        # are mounted. No navigation, layout or HTTP transport is simulated.
        page.evaluate("""async () => {
          const raw=p=>submitJSON(JSON.stringify(p)), api=async p=>JSON.parse(await raw(p))
          const data=await api({action:'state'})
          const app={key:'chart',version:null,data,get node(){return this.byID.get(this.key)},
            byID:new Map(data.nodes.map(n=>[n.id,n])),raw,api,
            settings:{author:'Local'},edit:async(changes,expected,id,toast,jsonFields)=>{
              window.saved=await api({action:'apply',changes,expected,jsonFields})
            }}
          const esc=x=>{const e=document.createElement('span'); e.textContent=x
                        return e.innerHTML.replaceAll('"','&quot;')}
          window.actions=new Actions(app,{$:id=>document.getElementById(id),
                                       esc,icon:()=>'',notify:()=>{}})
        }""")
        titles = [april["title"] + " · v1", may["title"] + " · v2"]
        page.evaluate("actions.links()")
        links = page.inner_text("#existing")
        page.evaluate("actions.repair()")
        choose = page.inner_text("#modal label")
        page.evaluate("actions.console()")
        page.fill("[name=cmd]", "packet units")
        page.click("#modal button.primary")
        page.wait_for_selector("#answer:visible")
        shown = page.text_content("#answer").encode()
        result = cli(db, "check-packet", "-", "--against", data=shown, any_status=True)
        page.evaluate("async()=>actions.editor(await actions.record('units',1))")
        page.fill("[name=use]", "Mark changed")
        page.click("#modal button.primary")
        page.wait_for_function("window.saved?.generation===2")
        revised = json.loads(cli(db, "show", "units"))
        # Retain the loaded chart while a separate client edits it. Capture
        # the clipboard argument locally, without reading the host clipboard.
        page.evaluate("""async () => {
          const a=actions.app
          a.data=await a.api({action:'state'})
          a.byID=new Map(a.data.nodes.map(n=>[n.id,n]))
          Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{window.copied=s}}})
        }""")
        selected = page.evaluate("actions.app.node.version")
        cli(db, "revise", "chart", "--title", "CLI change")
        with page.expect_download() as dl:
            page.evaluate("actions.packet()")
        packet = dl.value.path().read_bytes()
        page.evaluate("actions.run('copy')")
        copied = page.evaluate("window.copied").encode()
        expected = cli(db, "packet", "chart", "--version", str(selected)).rstrip(b"\n")
        details = {"playwright": version("playwright"), "chromium": browser.version,
                   "excerpt": {"links": links, "review": choose},
                   "pasted_packet_exit": result.returncode, "displayed": selected,
                   "downloaded": dl.value.suggested_filename,
                   "clipboard_argument_version": json.loads(copied)["version"]}
        checks = {
            "exact_pin_titles": all(x in links for x in titles),
            "all_changed_pins": all(x in choose for x in titles + ["June rainfall · v3"]),
            "pasted_receipt": result.returncode == 0,
            "download_after_cli": (selected == 1 and packet == expected
                                   and dl.value.suggested_filename == "chart-v1.packet.json"),
            "copy_after_cli": copied == wire(chart),
            "edited_use": revised["rules"]["use"] == ["Mark changed"],
            "untouched_avoid": revised["rules"]["avoid"] == protocol["rules"]["avoid"],
            "untouched_title": revised["title"] == protocol["title"],
            "untouched_body": revised["body"] == protocol["body"],
            "untouched_numbers": wire(revised["payload"]) == wire(protocol["payload"]),
        }
        browser.close()
    return {"details": details, "checks": checks}


def sdk(root, db, doc, cli, wire):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    rng = random.Random(845)
    nums = [-0.0, 1.0, 1, 0, 2**53-1, 1e-10, 1e-100, 1e-284, 5e-324, -1e-323,
            0.1+0.2, 0.1, 1e-6]
    for _ in range(10_000):
        number, = struct.unpack("!d", rng.randbytes(8))
        if abs(number) < 2**53:
            nums.append(number)
    payload = {"tag": "\n\r\t\0\u0085\u2028\u2029\ufeff 😀", "v": nums}
    doc["revisions"][2]["payload"] = payload
    cli(db, "import", "-", data=wire(doc))
    expected = cli(db, "packet", "chart", "--budget", "1000000").rstrip(b"\n")
    server = StdioServerParameters(command=str(root / "lattice"),
                                   args=["--db", str(db), "mcp", "--allow-write"])

    async def session():
        async with stdio_client(server) as (r, w), ClientSession(r, w) as client:
            await client.initialize()
            result = await client.call_tool("lattice_packet", {"id": "chart", "budget": 1000000})
            text = json.loads(result.content[0].text)["value"]
            structured = result.structuredContent["value"]
            op = {"op": "revise", "id": "chart", "payload": nums}
            changed = await client.call_tool("lattice_apply", {"expected": 1, "changes": [op]})
            stored = json.loads(cli(db, "show", "chart"))["payload"]
            return {"details": {"mcp": version("mcp"), "numeric_values": len(nums)},
                    "checks": {"sdk_text": wire(text) == expected,
                               "sdk_structured": wire(structured) == expected,
                               "source_values": wire(structured["output"]["payload"]) == wire(payload),
                               "sdk_write": not changed.isError and wire(stored) == wire(nums)}}

    return asyncio.run(session())

"""Advance a real guide through the public CLI. Default invocation is read-only."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "guide"))
import rendered  # noqa: E402

PRIOR = ROOT / "audit/atlas/ledger/gallery.json"
VERSION = "1.0.0-alpha.6"
STAGES = {"Zoom counterexample":(14,15), "Membership repaired":(14,15),
          "Frame edge":(14,15), "Short screens":(14,15),
          "Clear endpoints":(14,15), "New pictures":(14,1), "Virgo guide":(0,0)}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def call(db, *args, payload=None):
    return subprocess.check_output([ROOT / "lattice", "--db", db, *args],
                                   input=payload, cwd=ROOT, timeout=45)


def query(db, *args):
    return json.loads(call(db, *args))


def observe(db, name, expected, pinned=False):
    report = query(db, "diagnostics", *(("--lock",name) if pinned else ()))
    counts = len(report["direct"]), len(report["indirect"])
    print(name, counts, flush=True)
    assert counts == expected and not report["cycle"] and not report["unsettled"]


def apply(db, name, changes):
    step = query(db,"summary")["generation"]
    edits = changes + [dict(op="lock", name=name)]
    call(db, "apply", "-", payload=json.dumps(dict(expected=step, changes=edits)).encode())
    observe(db, name, STAGES[name])


def item(key, body, refs=(), facts=None, create=None):
    r = dict(id=key, body=body, links=[dict(to=t) for t in refs],
             author="Lattice release desk", op="revise")
    if create:
        r.update(op="create", title=create, kind="Caption" if key.startswith("text-") else "Capture",
                 role="Active" if key.startswith("text-") else "Seed")
    if facts:
        r["facts"] = facts
    return r


def start(db):
    query(db, "import", PRIOR)
    for stage, key, reason in [
        ("Zoom counterexample", "red", "On a reciprocal zoom, 7 became 3 at the half-pixel tie."),
        ("Membership repaired", "interim", "The same return shows 7. A visited group stays open while panning.")]:
        facts = dict(product=digest(HERE / (key+".sha256")), reason=reason)
        apply(db,stage,[item("release",VERSION,facts=facts)])


def retarget(db):
    assert query(db,"show","release")["facts"]["product"] == digest(HERE/"interim.sha256")
    fields = dict(product=digest(HERE/"count.sha256"),
                  reason="Show a hidden member even if the anchor leaves the frame, using the count only.")
    apply(db,"Frame edge",[item("release",VERSION,facts=fields)])
    for stage, target, reason in [
            ("Short screens", "toolbar", "Keep the toolbar clear of the projected pair in the guide."),
            ("Clear endpoints", "product", "Check both endpoints against controls after projection.")]:
        fields = dict(product=digest(HERE/(target+".sha256")), reason=reason)
        apply(db,stage,[item("release",VERSION,facts=fields)])


def finish(db):
    before = query(db,"export","-")["heads"]
    photos, texts, keys = [], [], []
    for f, lines in gallery().items():
        sid = Path(f).stem
        key = "shot-"+sid
        assertion = "text-"+sid
        path = "docs/screens/"+f
        facts = dict(path=path, version=VERSION, product=digest(HERE/"product.sha256"),
                     sha256=digest(ROOT/path))
        photos.append(item(key,"Chromium capture from the checked application.",["release"],
                           facts,None if key in before else f))
        texts.append(item(assertion,"\n".join(lines),[key],
                          create=None if assertion in before else "Caption · "+f))
        keys.append(assertion)
    apply(db,"New pictures",photos)
    texts.append(item("guide","Guide and captures checked against the Virgo application. See limits in the review.",
                      keys,dict(occurrences=digest(HERE.parent/"guide/expected.json"))))
    apply(db,"Virgo guide",texts)
    data = query(db,"export","-")
    check(data)
    query(db,"export",HERE/"gallery.json")
    packet = HERE/"guide.packet.json"
    with packet.open("xb") as dest:
        dest.write(call(db,"packet","guide"))
    call(db,"report",packet,HERE/"guide.html")


def gallery():
    expected = json.loads((HERE.parent/"guide/expected.json").read_bytes())
    return rendered.captions(rendered.require(ROOT, expected))


def check_history(doc):
    previous = json.loads(PRIOR.read_bytes())
    split = len(previous["locks"])
    for field in ("revisions","locks"):
        assert doc[field][:len(previous[field])] == previous[field]
    assert len(doc["locks"]) == split + len(STAGES) == 14
    assert doc["generation"] == previous["generation"] + len(STAGES)
    heads = previous["heads"].copy()
    for name, lock in zip(STAGES, doc["locks"][split:]):
        assert name == lock["name"] and not lock["unsettled"]
        if name == "New pictures":
            changed = [k for k in doc["heads"] if k.startswith("shot-")]
        elif name == "Virgo guide":
            changed = ["guide"] + [k for k in doc["heads"] if k.startswith("text-")]
        else:
            changed = ["release"]
        for key in changed:
            heads[key] = heads.get(key, 0) + 1
        assert lock["heads"] == heads, name
    assert doc["heads"] == heads and not doc["unsettled"]


def check(doc):
    check_history(doc)
    head = {r["id"]:r for r in doc["revisions"] if r["version"] == doc["heads"][r["id"]]}
    product = digest(HERE/"product.sha256")
    assert head["release"]["facts"]["product"] == product
    assert head["release"]["body"] == VERSION
    assert head["guide"]["facts"]["occurrences"] == digest(HERE.parent/"guide/expected.json")
    def check_pins(k, refs):
        assert [(r["to"], r["version"]) for r in head[k]["links"]] == [
            (t,head[t]["version"]) for t in refs]
    captions = gallery()
    keys = [Path(n).stem for n in captions]
    assert len(keys) == len(set(keys))
    assert set(head) == {"guide","release",*("shot-"+k for k in keys),*("text-"+k for k in keys)}
    check_pins("guide",["text-"+k for k in keys])
    for f, desc in captions.items():
        shot, text = "shot-"+Path(f).stem, "text-"+Path(f).stem
        assert head[text]["body"] == "\n".join(desc)
        check_pins(text,[shot])
        check_pins(shot,["release"])
        path="docs/screens/"+f
        assert head[shot]["facts"] == dict(path=path, version=VERSION,
            product=product, sha256=digest(ROOT/path))


def replay():
    original = HERE/"gallery.json"
    previous = json.loads(PRIOR.read_bytes())
    version = subprocess.check_output([ROOT/"lattice","--version"],text=True)
    assert version.strip().split()[-1] == VERSION
    subprocess.run(["sha256sum","--quiet","-c",HERE/"product.sha256"],cwd=ROOT,check=True)
    rendered.current(ROOT)
    with TemporaryDirectory() as temp:
        for ext in ("sqlite","json"):
            db = Path(temp)/("guide."+ext)
            query(db,"import",original)
            query(db,"verify")
            data=query(db,"export","-")
            for lock, counts in STAGES.items():
                observe(db,lock,counts,True)
            for stage, key in zip(STAGES,["red","interim","count","toolbar","product"]):
                inspected = query(db,"show","release","--lock",stage)
                assert inspected["facts"]["product"] == digest(HERE/(key+".sha256"))
            check(data)
            packet = HERE/"guide.packet.json"
            assert packet.read_bytes()==call(db,"packet","guide")
            receipt=query(db,"check-packet",packet,"--against")
            assert receipt["ok"] and receipt["warnings"]==0
            saved=Path(temp)/("guide-"+ext+".html")
            call(db,"report",packet,saved)
            assert saved.read_bytes()==(HERE/"guide.html").read_bytes()
            print(ext, len(data["locks"]), "locks with old history intact,", receipt["inputs"], "inputs")
        for change in ("old-image","caption","mixed-version","wrong-pin","placement","clean-lock","middle-lock"):
            bad=deepcopy(data)
            h={r["id"]:r for r in bad["revisions"]}
            if change=="old-image":
                bad["heads"]["shot-compare"]-=1
            if change=="caption":
                h["text-virgo"]["body"]="Look here"
            if change=="mixed-version":
                h["shot-atlas"]["facts"]["version"]="1.0.0-alpha.5"
            if change=="wrong-pin":
                h["shot-m87"]["links"][0]["version"]-=1
            if change=="placement":
                h["guide"]["facts"]["occurrences"]="0"*64
            if change=="clean-lock":
                bad["locks"][-1]["heads"]=previous["heads"]
            if change=="middle-lock":
                bad["locks"][-4]["heads"]=bad["locks"][-3]["heads"]
            try:
                check(bad)
            except AssertionError:
                print("Rejected",change)
            else:
                raise AssertionError(change)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if len(sys.argv)==1:
        if (ROOT/"audit/workbench/catalogue.py").is_file():
            print("Checking the current gallery. Replay the historical ledger at 7f98dd8.", flush=True)
            subprocess.run([sys.executable, "-B", "audit/workbench/catalogue.py"], cwd=ROOT, check=True)
        else:
            replay()
    elif len(sys.argv)==3:
        {"start":start,"retarget":retarget,"finish":finish}[sys.argv[1]](Path(sys.argv[2]).resolve())
    else:
        raise SystemExit("Run without arguments to replay")

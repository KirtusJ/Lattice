"""Exercise the ordinary Lattice CLI as a release editor. Use a temporary store."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = "b723838530b13dcc3009938ba62390f7d98571bf"
PAST = "Mixed gallery"
CANDIDATE = "New application"
SHOTS = "Captures pending review"
FINAL = "Reviewed guide"
REPAIR = "Selected caption correction"
RECAPTURE = "Recaptured after correction"
DELIVERY = "Publication"
VERSION = "1.0.0-alpha.5"


def run(*args, payload=None):
    return subprocess.check_output(args, cwd=ROOT, input=payload, timeout=60)


def cli(db, *args, payload=None):
    return json.loads(run(ROOT/"lattice", "--db", db, *args, payload=payload))


def commit(db, edits):
    payload = dict(expected=cli(db, "summary")["generation"], changes=edits)
    return cli(db, "apply", "-", payload=json.dumps(payload).encode())


def content(path, historical=False):
    return run("git", "show", OLD+":"+path) if historical else (ROOT/path).read_bytes()


def inspect_pages(historical=False):
    """Require all public screenshot references to be declared, with captions."""
    gallery = defaultdict(list)
    paths = ["README.md", "docs/volume.md", "docs/operator.md", "docs/placement.md"]
    if not historical:
        paths.append("docs/atlas.md")
    for name in paths:
        text = content(name, historical).decode()
        for alt, filename in re.findall(r"!\[([^\]]+)\]\((?:docs/)?screens/([a-z0-9.-]+)\)", text):
            gallery[filename].append(name+" · "+alt)
    return dict(sorted(gallery.items()))


def sid(filename):
    return Path(filename).stem


def link(key, version=None):
    return dict(to=key, **({"version":version} if version else {}))


def seed(key, title, **fields):
    return dict(op="create", id=key, title=title, author="Lattice release desk", **fields)


def revise(key, **fields):
    return dict(op="revise", id=key, author="Lattice release desk", **fields)


def measure(db, label, expected):
    d = cli(db, "diagnostics")
    direct = {e["source"] for e in d["direct"]}
    print(label, len(d["direct"]), "stale links", len(d["indirect"]), "upstream", sorted(direct))
    assert (len(d["direct"]), len(d["indirect"])) == expected, d
    assert not d["cycle"] and not d["unsettled"]


def begin(db):
    cli(db, "init", "Lattice · keeping the guide current")
    edits = [seed("release", "Guide target", body="1.0.0-alpha", kind="Release")]
    for n in (2,3,4):
        edits.append(revise("release",body=f"1.0.0-alpha.{n}"))
    gallery = inspect_pages(True)
    assert len(gallery)==9
    for filename, captions in gallery.items():
        path = "docs/screens/"+filename
        sha = run("git","log","-1","--format=%H",OLD,"--",path).decode().strip()
        version = re.search(r'^VERSION = "([^"]+)"',run("git","show",sha+":core/document.py").decode(),re.M)[1]
        number = 1 if version.endswith("alpha") else int(version.rsplit(".",1)[1])
        edits.append(seed("shot-"+sid(filename),filename,kind="Capture",
                          body="Last change in Git. Generating executable unverified.",
                          links=[link("release",number)],
                          facts=dict(path=path, commit=sha, version=version,
                                     sha256=sha256(content(path,True)).hexdigest())))
        edits.append(seed("text-"+sid(filename),"Caption · "+filename,role="Active",kind="Caption",
                          body="\n".join(captions),links=[link("shot-"+sid(filename))]))
    edits.append(seed("guide","Do these illustrations describe this release?",role="Catalyst",
                      body="The current guide combines images last changed across several releases.",
                      links=[link("text-"+sid(k)) for k in gallery]))
    commit(db, edits+[dict(op="lock",name=PAST)])
    measure(db, PAST, (6,7))
    assert cli(db,"why","guide","release")["found"]
    print("Mixed gallery history locked")


def finish(db):
    # A staged import can be replayed without a Git checkout.
    manifest = HERE/"product.sha256"
    manifest_hash = sha256(manifest.read_bytes()).hexdigest()
    commit(db,[revise("release",body=VERSION,facts=dict(product=manifest_hash)),
               dict(op="lock",name=CANDIDATE)])
    measure(db,CANDIDATE,(9,10))
    # Counterfactual. Repinning every capture would clear the flags even
    # though we have not changed a single historical image or caption.
    with TemporaryDirectory() as scratch:
        trial = Path(scratch)/"shortcut.json"
        cli(db,"export",trial)
        records = cli(trial,"export","-")
        ids = [k for k in records["heads"] if k.startswith("shot-")]
        for prefix in ("shot-","text-","guide"):
            commit(trial,[dict(op="repair",id=k) for k in records["heads"] if k.startswith(prefix)])
        measure(trial,"Wrong shortcut",(0,0))
        assert len(ids)==9
        assert len([k for k in ids if cli(trial,"show",k)["facts"]["version"]!=VERSION])==9
    gallery=inspect_pages()
    existing=cli(db,"export","-")["heads"]
    captures, captions = [], []
    for filename, body in gallery.items():
        path="docs/screens/"+filename
        data = dict(body="Captured in Chromium from the application manifest.",
                    facts=dict(path=path,version=VERSION,product=manifest_hash,
                               sha256=sha256(content(path)).hexdigest()),links=[link("release")])
        key="shot-"+sid(filename)
        captures.append(revise(key,**data) if key in existing else seed(key,filename,kind="Capture",**data))
        item="text-"+sid(filename)
        fields=dict(body="\n".join(body),links=[link(key)])
        captions.append(revise(item,**fields) if item in existing else
                        seed(item,"Caption · "+filename,role="Active",kind="Caption",**fields))
    commit(db,captures+[dict(op="lock",name=SHOTS)])
    measure(db,SHOTS,(9,1))
    commit(db,captions+[revise("guide",body="Images and captions reviewed on the locked build. Renderer-dependent.",
                               links=[link("text-"+sid(k)) for k in gallery]),
                        dict(op="lock",name=FINAL)])
    measure(db,FINAL,(0,0))
    cli(db,"verify")
    cli(db,"export", HERE/"gallery.json")


def advance(db):
    """Record a real post-review product change without discarding the first pass."""
    assert cli(db, "summary")["generation"] == 4
    gallery=inspect_pages()
    previous=cli(db,"export","-")
    states={r["id"]:r for r in previous["revisions"]}
    new=sha256((HERE/"product.sha256").read_bytes()).hexdigest()
    assert new!=states["release"]["facts"]["product"]
    commit(db,[revise("release",body=VERSION,facts=dict(product=new,reason="Selected Field caption fallback")),
               dict(op="lock",name=REPAIR)])
    measure(db,REPAIR,(14,15))
    captures, captions = [], []
    for filename, body in gallery.items():
        key="shot-"+sid(filename)
        facts=states[key]["facts"].copy()
        before=facts["sha256"]
        facts.update(product=new,sha256=sha256(content(facts["path"])).hexdigest())
        same=facts["sha256"]==before
        print(filename, "same bytes" if same else "changed bytes")
        captures.append(revise(key,body="Captured again after Field change. "+
                               ("Identical bytes." if same else "Different bytes."),facts=facts,links=[link("release")]))
        captions.append(revise("text-"+sid(filename),body="\n".join(body),links=[link(key)]))
    commit(db,captures+[dict(op="lock",name=RECAPTURE)])
    measure(db,RECAPTURE,(14,1))
    commit(db,captions+[revise("guide",body="Rechecked after the selected Field caption fix.",
                               links=[link("text-"+sid(k)) for k in gallery]),
                        dict(op="lock",name=DELIVERY)])
    measure(db,DELIVERY,(0,0))
    cli(db,"verify")
    check(cli(db,"export","-"))


def check(data):
    latest={r["id"]:r for r in data["revisions"] if r["version"]==data["heads"][r["id"]]}
    product = latest["release"]["facts"]["product"]
    assert sha256((HERE/"product.sha256").read_bytes()).hexdigest()==product
    assert latest["release"]["body"]==VERSION==run(ROOT/"lattice","--version").decode().strip().split()[-1]
    run("sha256sum","--quiet","-c",HERE/"product.sha256")
    gallery=inspect_pages()
    assert set(gallery)=={f.name for f in (ROOT/"docs/screens").iterdir() if f.is_file()}
    assert {x["to"] for x in latest["guide"]["links"]}=={"text-"+sid(k) for k in gallery}
    for filename, body in gallery.items():
        shot=latest["shot-"+sid(filename)]
        text=latest["text-"+sid(filename)]
        assert text["body"]=="\n".join(body)
        assert [x["to"] for x in text["links"]]==[shot["id"]]
        assert [x["to"] for x in shot["links"]]==["release"]
        expected=shot["facts"]
        assert expected["path"]=="docs/screens/"+filename
        assert expected["version"]==VERSION and expected["product"]==product
        assert sha256(content(expected["path"])).hexdigest()==expected["sha256"]


def replay():
    from copy import deepcopy
    original=HERE/"gallery.json"
    with TemporaryDirectory() as scratch:
        for extension in ("json","sqlite"):
            db=Path(scratch)/("copy."+extension)
            cli(db,"import",original)
            measure(db,DELIVERY,(0,0))
            data=cli(db,"export","-")
            check(data)
            for lock,n in [(PAST,6),(CANDIDATE,9),(SHOTS,9),(FINAL,0),(REPAIR,14),(RECAPTURE,14),(DELIVERY,0)]:
                assert len(cli(db,"diagnostics","--lock",lock)["direct"])==n
            assert cli(db,"show","shot-compare","--lock",PAST)["facts"]["version"]=="1.0.0-alpha.2"
            print(extension, "seven locks and guide checked")
        for key, lock, count in (("old", ["--lock", PAST], 3), ("guide", [], 0)):
            target=HERE/(key+".packet.json")
            assert run(ROOT/"lattice","--db",db,"packet","guide",*lock)==target.read_bytes()
            receipt=cli(db,"check-packet",target,"--against")
            assert receipt["ok"] and receipt["warnings"]==count
            dest=Path(scratch)/(key+".html")
            cli(db,"report",target,dest)
            assert dest.read_bytes()==(HERE/(key+".html")).read_bytes()
            print(key,receipt["inputs"],"inputs",receipt["warnings"],"packet warnings")
        for change in ("swap","crop","rewrite","old pair"):
            altered=deepcopy(data)
            versions={r["id"]:r for r in altered["revisions"]}
            shot=versions["shot-compare"]
            text=versions["text-compare"]
            if change=="swap":
                text["links"][0]["to"]="shot-delta"
            if change=="crop":
                shot["facts"]["sha256"]=sha256(content(shot["facts"]["path"])[:1024]).hexdigest()
            if change=="rewrite":
                text["body"]="A successful review of all citations"
            if change=="old pair":
                # Restore the old consistent pair and leave the current target selected.
                altered["heads"]["shot-compare"]=1
                altered["heads"]["text-compare"]=1
                for link_row in versions["guide"]["links"]:
                    if link_row["to"]=="text-compare":
                        link_row["version"]=1
            try:
                check(altered)
            except AssertionError:
                print("Rejected",change)
            else:
                raise AssertionError(change)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if len(sys.argv)==1:
        replay()
    elif len(sys.argv)==3:
        {"begin":begin,"finish":finish,"advance":advance}[sys.argv[1]](Path(sys.argv[2]).resolve())
    else:
        raise SystemExit("Run without arguments to replay")

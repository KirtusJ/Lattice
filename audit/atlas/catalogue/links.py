"""Run in the repository to compare guides, old graphics, pins and captions. No writes."""
from pathlib import Path
import collections, json, hashlib, re, subprocess, sys
root=Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root/"audit/virgo/guide"))
import rendered

rendered.redirect(root)
D=root/"audit/atlas/ledger"
G=json.loads((D/"gallery.json").read_bytes())
ROWS={(r["id"],r["version"]):r for r in G["revisions"]}
def lookup(heads,key):return ROWS[key,heads[key]]
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(["git",*args])
guides=[*rendered.guides(root), "audit/atlas/gallery/README.md", "audit/atlas/ledger/README.md"]
rendered.check_links(root, guides)
refs=rendered.captions(row for name in guides for row in rendered.read(root, name).images)
assert set(refs)==set(x.name for x in (root/"docs/screens").iterdir())
print(sum(map(len,refs.values())),"captions for",len(refs),"files")
def check_phase(gitref,lock):
    heads=next(x["heads"] for x in G["locks"] if x["name"]==lock)
    images=[key for key in heads if key.startswith("shot-")]
    hashes,wrong=set(),0
    for key in images:
        shot=lookup(heads,key)
        facts=shot["facts"]
        path=facts["path"]
        if gitref:
            change=git("log","-1","--format=%H",gitref,"--",path).decode().strip()
            assert facts['commit']==change
            hashes.add(change)
            version=re.search(rb'^VERSION = "([^"]*)"',git("show",change+":core/document.py"),re.M)[1].decode()
            assert version==facts["version"]
            image=git("show",gitref+":"+path)
            wrong+=version!=lookup(heads,"release")["body"]
        else:
            image=Path(path).read_bytes()
            skey="text-"+key[5:]
            assert sorted(lookup(heads,skey)["body"].splitlines())==sorted(refs[Path(path).name])
            assert facts["version"]==lookup(heads,"release")["body"]
            assert facts["product"]==sha((D/"product.sha256").read_bytes())
        assert sha(image)==facts["sha256"], path
    if gitref:print(gitref,len(images),"files across",len(hashes),"commits,",wrong,"earlier release labels")
    else:print(lock,len(images),"images agree with their captions and receipts")
check_phase("b723838","Mixed gallery")
check_phase(None,G["locks"][-1]["name"])
counts={name:(int(a),int(b)) for name,a,b in re.findall(r"^\| ([^|]+) \| (\d+) \| (\d+) \|", (D/"README.md").read_text(), re.M)}
assert set(counts)=={lock["name"] for lock in G["locks"]}
for lock in G["locks"]:
    h=lock["heads"]
    mismatched,reverse=[],collections.defaultdict(set)
    for key in h:
        for pin in lookup(h,key)["links"]:
            reverse[pin["to"]].add(key)
            if h[pin["to"]]!=pin["version"]:mismatched.append(key)
    upstream=set(mismatched)
    while True:
        outer={u for key in upstream for u in reverse[key]}-upstream
        if not outer:break
        upstream|=outer
    assert counts[lock["name"]]==(len(mismatched),len(upstream-set(mismatched)))
    print(lock["name"],len(mismatched),"direct",len(upstream-set(mismatched)),"indirect")
assert all(sha(Path(entry[66:]).read_bytes())==entry[:64] for entry in (D/"product.sha256").read_text().splitlines())
print("Checked",len((D/"product.sha256").read_text().splitlines()),"product receipts.")

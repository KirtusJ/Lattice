"""Probe whether transmitted titles and section kinds distinguish valid routes."""
from pathlib import Path
import subprocess, tempfile, json
with tempfile.TemporaryDirectory() as td:
    cmd=["./lattice","--db",str(Path(td)/"sample.json")]
    def run(*args,body=None):
        return json.loads(subprocess.check_output(cmd+list(args),input=json.dumps(body).encode(),timeout=10))
    run("init","Estuary")
    paths=[[None,"Unnamed section"],["Unnamed section",None],["A › B","C"],["A","B › C"]]
    ops=[dict(op="create",id="sample"+str(i),title="Tag "+str(i),components=[dict(type="lattice/section/v1",path=p+["R"]*7)]) for i,p in enumerate(paths)]
    run("apply","-",body=dict(expected=0,changes=ops))
    f=run("regions")
    seen=set()
    for group in f["groups"]:
        child=run("regions",group["key"],"--snapshot",f["snapshot"])
        k=child["nodes"][0]["id"]
        seen.add(k)
        print(json.dumps([paths[int(k[-1])],group["title"],group["kind"],group["count"],group["key"]],ensure_ascii=False))
    assert len(seen)==4
    print("distinct route descriptions:",len(set((g["title"],g["kind"],g["count"]) for g in f["groups"])))

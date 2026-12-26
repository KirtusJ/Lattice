"""Run from built checkout: python3 -B /path/to/replay.py. Synthetic data only."""
import contextlib, concurrent.futures, http.client, json, os, pathlib, re, select, signal, sqlite3, subprocess, tempfile, time, threading

def cli(db, *args, data=None, code=0):
    p=subprocess.run(["./lattice","--db",str(db),*args],input=json.dumps(data).encode() if data else None, capture_output=True, timeout=12)
    assert p.returncode in (code if isinstance(code,tuple) else [code]), (p.returncode,p.stderr)
    return p.returncode,json.loads(p.stderr if p.returncode else p.stdout)

@contextlib.contextmanager
def serve(db, reader):
    with subprocess.Popen(["./lattice","--db",str(db),"serve","--port","0","--workers","6","--announce"]+(["--regions-only"] if reader else []),stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        try:
            assert select.select([p.stdout],[],[],12)[0]
            ad=json.loads(p.stdout.readline())
            host=ad["url"].split("/")[2]
            assert host.startswith("127.0.0.1:") and ad["mode"]==("regions-only" if reader else "workbench")
            with contextlib.closing(http.client.HTTPConnection(host,timeout=8)) as c:
                c.request("GET","/regions")
                html=c.getresponse().read()
                token=re.search(b'name="lattice-session" content="([^"]+)"',html)[1].decode()
            def send(data, status=200, delay=False):
                c=http.client.HTTPConnection(host, timeout=10)
                b=json.dumps(data).encode()
                c.request("POST","/api",b[:-1] if delay else b,{"Content-Type":"application/json","X-Lattice":token,"Origin":"http://"+host,"Content-Length":str(len(b))})
                def finish():
                    with contextlib.closing(c):
                        if delay: c.send(b[-1:])
                        r=c.getresponse()
                        payload=json.loads(r.read())
                        assert r.status in (status if isinstance(status,tuple) else [status]),(r.status,payload)
                        return payload
                return finish if delay else finish()
            yield p,send
            if p.poll() is None: p.terminate()
            assert p.wait(10)==0 and p.stderr.read()==b""
        finally:
            if p.poll() is None: p.kill()

def batch(n,*changes):
    return dict(expected=n,changes=list(changes))

def fixture(db,tag):
    cli(db,"init","Survey")
    def create(k,path,**kw):
        return dict(op="create",id=k,title=k+" title",body=tag+" body",components=[dict(type="lattice/section/v1",path=path)],**kw)
    payload=batch(0,create("submerged",["Bank"]),create("direct",[],links=[dict(to="submerged")]),dict(op="lock",name="Earlier"),dict(op="revise",id="submerged",title="Sonar"))
    cli(db,"apply","-",data=payload)

def exercise(folder,driver):
    db=folder/("map.json" if driver=="json" else "map.sqlite")
    fixture(db,"first")
    with contextlib.ExitStack() as stack:
        if driver=="wal":
            dbcon=stack.enter_context(contextlib.closing(sqlite3.connect(db)))
            assert dbcon.execute("pragma journal_mode=wal").fetchone()==("wal",)
            dbcon.execute("pragma wal_autocheckpoint=0")
        proc,get=stack.enter_context(serve(db,True))
        root={"action":"region"}
        a=get(root)
        assert a==cli(db,"regions")[1] and a["omitted"]==1 and a["edges"]==[]
        assert all(x not in json.dumps(a) for x in ("submerged","Sonar","first body"))
        def key(f):
            return dict(action="region",snapshot=f["snapshot"],key=f["groups"][0]["key"])
        old=get(dict(root,lock="Earlier"))
        get(dict(key(a),lock="Earlier"),400)
        assert get(dict(key(old),lock="Earlier"))["nodes"][0]["version"]==1
        b=get(key(a))
        assert b["nodes"][0]["version"]==2
        detail=dict(key(a),action="timeDetail",id="submerged",version=2,expected=1,regionExcerpt=True)
        assert get(detail)==dict(body="first body",long=False,count=0)
        get(dict(detail,key="root"),400)
        get(dict(action="apply",**batch(1,dict(op="rename",name="Denied"))),403)
        pending=get(detail,409,True)
        assert get(root)==a
        if driver=="wal":
            cli(db,"apply","-",data=batch(1,dict(op="revise",id="submerged",body="second body")))
        else:
            other=folder/("fresh"+db.suffix)
            fixture(other,"second")
            os.replace(other,db) # Quiescent store only. No active SQLite connection.
        assert pending()["code"]=="conflict"
        for stale in (key(a),dict(root,snapshot=a["snapshot"]),detail):
            assert get(stale,409)["code"]=="conflict"
        fresh=get(root)
        assert fresh==cli(db,"regions")[1] and fresh["snapshot"]!=a["snapshot"]
        assert fresh["generation"]==(2 if driver=="wal" else 1)
        sub=get(key(fresh))
        assert get(dict(detail,**{k:v for k,v in key(fresh).items() if k!="action"},expected=fresh["generation"],version=sub["nodes"][0]["version"]))["body"]=="second body"
        server,post=stack.enter_context(serve(db,False))
        winners=[]
        for i in range(6):
            seed=get(root)
            n=seed["generation"]
            def rename(side):
                return batch(n,dict(op="rename",name=side+str(i)))
            # Prestart HTTP body and race a separate CLI process. Stagger to exercise both paths.
            finish=post(dict(action="apply",snapshot=seed["snapshot"],**rename("Web")), (200,409),True)
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                edit=pool.submit(cli,db,"apply","-",data=rename("CLI"),code=(0,3))
                if i%2: time.sleep(.16)
                readers=[pool.submit(get,key(seed),(200,409)) for _ in range(3)]
                response=finish()
                code,payload=edit.result()
                assert ("generation" in response)==(code==3)
                for future in readers:
                    row=future.result()
                    assert row==sub or row.get("code")=="conflict"
            winner="Web" if code else "CLI"
            winners.append(winner)
            get(key(seed),409)
            updated=get(root)
            assert updated==post(root)==cli(db,"regions")[1]
            assert updated["name"]==winner+str(i) and updated["generation"]==n+1
            sub=get(key(updated))
        n=updated["generation"]
        finish=post(dict(action="apply",snapshot=updated["snapshot"],**batch(n,dict(op="rename",name="Drained"))),200,True)
        assert post(root)==updated
        server.send_signal(signal.SIGINT)
        time.sleep(.4)
        assert server.poll() is None
        receipt=finish()
        assert server.wait(8)==0
        assert get(root)["name"]=="Drained"
        assert cli(db,"verify")[1]["sha256"]==receipt["sha256"]==get(root)["snapshot"]
        print(driver,"ok","race winners",winners,"final generation",n+1,flush=True)

for driver in ("json","sqlite","wal"):
    with tempfile.TemporaryDirectory() as folder:
        exercise(pathlib.Path(folder),driver)

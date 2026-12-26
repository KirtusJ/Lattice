"""Exercise installed CLI and actual MCP stdin across both stores. Run from a built checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess


def main():
    with TemporaryDirectory() as t:
        for ext in ['sqlite','json']:
            driver(Path(t),ext)


def driver(folder,ext):
    path=folder/("Survey #1 ? ⚓."+ext)
    def cli(*args, data=b'', expected=0):
        p=subprocess.run(['./lattice','--db',path,*args],input=data,timeout=12,
                         capture_output=True,env=dict(os.environ,PYTHONIOENCODING="ascii"))
        assert p.returncode==expected, (args,p.returncode,p.stderr)
        return p.stdout
    cli('init','Δ')
    cli('apply','schemas/examples/changes.json')
    old=cli('export')
    assert cli('--pretty','export')==old
    command=json.dumps({"expected":1,"changes":[{"op":"rename","name":"Δ false"},
                           {"op":"revise","id":"absent","title":"X"}]}).encode()
    cli('apply','-',data=command,expected=2)
    assert cli('export')==old
    packet=cli('packet','chart')
    cli('check-packet','-','--against',data=packet)
    init={"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}
    rename={"expected":1,"changes":[{"op":"rename","name":"Δ renamed"}]}
    def msg(i,method,**params):
        return dict(jsonrpc="2.0",method=method,params=params,**({"id":i} if i else {}))
    requests=[msg("hello","initialize",**init),msg(None,"notifications/initialized"),
              msg(1,"tools/call",name="lattice_packet",arguments={"id":"chart"}),
              msg(2,"tools/call",name="lattice_apply",arguments=rename),
              msg(3,"tools/call",name="lattice_apply",arguments=rename),
              msg(4,"resources/read",uri="lattice://workspace/summary")]
    wire=b''.join(json.dumps(m).encode()+b'\n' for m in requests)
    for flags in [(),('--allow-write',)]:
        replies=list(map(json.loads,cli("mcp",*flags,data=wire).split(b'\n')[:-1]))
        assert [x['id'] for x in replies]==["hello",1,2,3,4]
        assert replies[1]['result']['structuredContent']['value']==json.loads(packet)
        summary=json.loads(replies[-1]['result']['contents'][0]['text'])
        if not flags:
            assert all('error' in r for r in replies[2:4])
            assert cli("export")==old and summary["generation"]==1
        else:
            assert replies[2]['result']['isError'] is False and replies[3]['result']['isError'] is True
            assert summary["name"]=="Δ renamed" and summary["generation"]==2
    cli('check-packet','-','--against',data=packet,expected=3)
    assert json.loads(cli('verify'))['ok']
    print(ext, "canonical export, failed batch atomicity, packet parity, read-only refusal, writable retry, stale packet refusal, verify OK")


if __name__=='__main__':
    main()

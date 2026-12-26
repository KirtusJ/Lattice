import json, os, pathlib as p, subprocess as sp,sys
d=p.Path(__file__).resolve().parent
exe=p.Path(os.environ.get('LATTICE_ROOT', d.parents[1]))/'lattice'
out=d/sys.argv[1]
out.mkdir()
env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1",LC_ALL="C.UTF-8")
def run(*args,stdin=b''):
    s=sp.run([exe,*args],input=stdin,capture_output=True,cwd=out,env=env)
    return s.returncode,s.stdout,s.stderr
for depth in (27,28,29,30):
    payload=1
    for i in range(depth):payload=[payload]
    batch={'expected':0,'changes':[{'op':'create','id':'A','title':'Measurement','payload':payload}]}
    messages=[
      {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','clientInfo':{'name':'pressreview','version':'1'},'capabilities':{}}},
      {'jsonrpc':'2.0','method':'notifications/initialized'},
      {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'lattice_apply','arguments':batch}},
      {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'lattice_summary','arguments':{}}},
    ]
    req=''.join(json.dumps(msg)+'\n' for msg in messages).encode()
    (out/f'{depth}.input').write_bytes(req)
    cs,ms=f'cli{depth}.json',f'mcp{depth}.json'
    for db in [cs,ms]:
        assert run('--db',db,'init')[0]==0
    cli=run('--db',cs,'apply','-',stdin=json.dumps(batch).encode())
    mcp=run('--db',ms,'mcp','--allow-write',stdin=req)
    (out/f'{depth}.output').write_bytes(mcp[1])
    resp,summary=map(json.loads,mcp[1].splitlines()[1:])
    print(depth,len(req.splitlines()[2]),'CLI',cli[0],'MCP',resp.get('error','ok'),'Final generation',summary['result']['structuredContent']['generation'])

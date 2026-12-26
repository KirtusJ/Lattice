"""Single-examiner reproducible smoke exercise using only the actual command interface."""
import json,os,sys,subprocess as sp,pathlib as p,sqlite3,platform
root=p.Path(__file__).resolve().parent
exe=p.Path(os.environ.get('LATTICE_ROOT', root.parents[1]))/'lattice'
out=root/sys.argv[1]
out.mkdir()
env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1",LC_ALL="C.UTF-8")
log=(out/'workflow.jsonl').open('w',encoding='utf-8')

def invoke(*args,store='press.sqlite',stdin=None,rc=0,raw=False):
    cmd=[exe,'--db',store,*args]
    inp=None if stdin is None else json.dumps(stdin,ensure_ascii=False).encode()
    proc=sp.run(cmd,input=inp,cwd=out,capture_output=True,env=env)
    value=json.loads(proc.stderr or proc.stdout)
    print(json.dumps(dict(args=cmd[1:],stdin=stdin,rc=proc.returncode,result=value),ensure_ascii=False),file=log,flush=True)
    assert proc.returncode==rc and bool(proc.stderr)==bool(rc), (args,rc,proc.returncode,proc.stderr,proc.stdout)
    return proc.stdout if raw else value

print('CLI',sp.check_output([exe,'--version'],env=env).decode().strip(),platform.system(),platform.machine(),platform.python_version())
invoke('init','Press trial')
batch={'expected':0,'changes':[
 {'op':'create','id':'credit','title':'Rights line','kind':'Protocol','rules':{'use':['Credit © South Pier.'],'avoid':['Do not crop.']}},
 {'op':'create','id':'frame','title':'Pier exposure','facts':{'caption':'Workers at "Pier 4"','source':r'June\proofs'},'payload':{'ISO':800,'roll':'June Å','contrast':-0.0},'links':[{'to':'credit'}]},
 {'op':'create','id':'mock','title':'Art choice','role':'Catalyst','body':'Use the ISO 800 frame.','links':[{'to':'frame','type':'prints','propagate':True}]},
 {'op':'create','id':'poster','title':'Poster','links':[{'to':'mock','type':'uses'}]},
 {'op':'create','id':'caps','title':'Caption sheet','links':[{'to':'mock','type':'describes','propagate':True}]},
 {'op':'lock','name':'Press trial'}]}
(out/'batch.json').write_text(json.dumps(batch,ensure_ascii=False,indent=2)+'\n')
assert invoke('apply','batch.json')['generation']==1
first=invoke('export',raw=True)
assert invoke('apply','batch.json',rc=3)['code']=='conflict'
bad={'expected':1,'changes':[{'op':'rename','name':'Changed'},{'op':'revise','id':'frame','links':[{'to':'mock','version':5}]}]}
assert invoke('apply','-',stdin=bad,rc=2)['code']=='missing'
assert first==invoke('export',raw=True)
assert invoke('guidance','poster')==[]
assert [(e['id'],e['depth']) for e in invoke('guidance','caps')]==[('credit',3)]
assert invoke('why','frame','caps','--reverse')['path']==['frame','mock','caps']
assert [(e['id'],e['impact']) for e in invoke('impact','frame')]==[('mock',1),('caps',2),('poster',2)]
for term in ['Pier 4','Workers at "Pier 4"',r'June\proofs',r'June\\proofs','June Å']:
    print('search',repr(term),invoke('search',term)['total'])
invoke('revise','frame','--data','{"payload":{"ISO":400}}','--expected','1')
invoke('revise','frame','--data','{"payload":{"ISO":200}}','--base','1','--expected','2')
assert invoke('compare','frame','2','--to','3')['commonAncestor']==1
invoke('canon','frame','no')
assert invoke('repair','mock',rc=3)['code']=='conflict'
cur=invoke('diagnostics')
assert len(cur['direct'])==1 and cur['direct'][0]['drift']==2 and cur['direct'][0]['noCanon'] and cur['indirect']==['caps','poster']
assert invoke('show','mock')['role']=='Catalyst'
invoke('canon','frame','yes')
invoke('repair','mock')
m=invoke('show','mock')
assert m['role']=='Catalyst' and m['version']==2 and m['links'][0]['version']==3 and m['body']=='Use the ISO 800 frame.'
assert invoke('show','mock','--lock','Press trial')['links'][0]['version']==1
invoke('select','frame','2')
assert invoke('summary')['generation']==7
assert [(r['id'],r['version']) for r in invoke('trace','caps')]==[('caps',1),('mock',1),('frame',1),('credit',1)]
assert [(r['source'],r['version'],r['head']) for r in invoke('diagnostics')['direct']]==[('caps',1,2),('mock',3,2),('poster',1,2)]
with sqlite3.connect(f'file:{out}/press.sqlite?mode=ro',uri=True) as db:
    drift=db.execute('SELECT source, revision, target, pin, head FROM dependencies WHERE drift ORDER BY source').fetchall()
assert drift==[('caps',1,'mock',1,2),('mock',2,'frame',3,2),('poster',1,'mock',1,2)]
print('SQL',drift)
wire=invoke('packet','caps',raw=True)
obj=json.loads(wire)
assert [(e['id'],e['head']) for e in obj['warnings']]==[('mock',2),('frame',2)]
assert [e['id'] for e in obj['guidance']]==['credit']
assert obj['inputs'][1]['payload']['ISO']==800
assert b'-0.0' in wire
(out/'caps.packet.json').write_bytes(wire)
status=invoke('check-packet','caps.packet.json','--against')
assert status['bytes']==len(wire)-1
assert invoke('packet','caps','--budget',str(len(wire)-2),rc=2)['code']=='too_large'
print('check',status)
invoke('report','caps.packet.json','caps.html')
html=(out/'caps.html').read_text()
for phrase in ['Do not crop.', '© South Pier.', 'Use the ISO 800 frame.','-0.0']:
    assert phrase in html,phrase
invoke('verify')
invoke('export','backup.json')
backup=(out/'backup.json').read_bytes()
invoke('validate','backup.json')
invoke('import','backup.json',store='proofs.json')
invoke('verify',store='proofs.json')
assert backup==invoke('export',raw=True,store='proofs.json')
assert wire==invoke('packet','caps',raw=True,store='proofs.json')
invoke('export','second.json',store='proofs.json')
invoke('import','second.json',store='return.sqlite')
invoke('verify',store='return.sqlite')
assert backup==invoke('export',raw=True,store='return.sqlite')
print('archive',len(backup),'HTML',len(html.encode()),'CLI wire',len(wire))
messages=[
 {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','clientInfo':{'name':'pressreview','version':'1'},'capabilities':{}}},
 {'jsonrpc':'2.0','method':'notifications/initialized'},
 {'jsonrpc':'2.0','id':2,'method':'tools/list'},
 {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'lattice_packet','arguments':{'id':'caps'}}},
]
req=''.join(json.dumps(msg)+'\n' for msg in messages)
for store in ['press.sqlite','proofs.json']:
    resp=sp.check_output([exe,'--db',store,'mcp'],input=req.encode(),cwd=out,env=env)
    (out/(store+'.mcp.jsonl')).write_bytes(resp)
    init,tools,result=map(json.loads,resp.splitlines())
    assert len(tools['result']['tools'])==14 and not result['result']['isError']
    assert result['result']['structuredContent']==json.loads(result['result']['content'][0]['text'])=={'generation':7,'value':obj}
    print(store,'MCP matches CLI')
    invoke('rename','Desk copy',store=store)
    assert invoke('check-packet','caps.packet.json',store=store)['ok']
    assert invoke('check-packet','caps.packet.json','--against',rc=3,store=store)['code']=='conflict'
print('OK')

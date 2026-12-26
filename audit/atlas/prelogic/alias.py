"""Characterize mutable Python results from a disposable local workspace."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from core.document import blank, digest, validate
from core.workspace import apply
from core.query import query
from core.render import layout, volume
from core.field import field
from core.workspace import View

doc=apply(blank('Trial'),[
    dict(op='create', id='r', title='Position', facts={'metres': 8}),
    dict(op='lock', name='Original'),
    dict(op='revise', id='r', body='New calculation'),
], 0, lambda:'2026-12-26T00:00:00Z')[0]
prior=digest(doc)
packet=query(doc, dict(query='packet', id='r'))
packet['output']['facts']['metres']=17
assert prior==digest(doc)
result=query(doc, dict(query='show', id='r'))
result['facts']['metres']=98
assert validate(doc)
print('document digest unchanged:',prior==digest(doc))
print('values by version:',[x['facts']['metres'] for x in doc['revisions']])
print('Original now shows:',query(doc, dict(query='show', id='r', lock='Original'))['facts']['metres'])
print('generation:',doc['generation'])

def second():
    d=apply(blank('Other'),[dict(op='create',id='s',title='Separate')],0)[0]
    return View(d)

for mode,fn in [
    ('layout',lambda v:layout(v,v.keys,640,640)),
    ('volume',lambda v:volume(v,v.keys)),
    ('field',field),
]:
    fresh=fn(second())
    before=fresh[0][0]
    fresh[0][0]=987654
    after=fn(second())[0][0]
    print(mode,before,after)

for name,args in [('guidance',{}),('compare',{'version':1})]:
    d=apply(blank('Lib'),[
        dict(op='create',id='p',title='Method',kind='Protocol',rules={'use':['Verify'], 'avoid':[]}),
        dict(op='revise',id='p',rules={'use':['Recheck'], 'avoid':[]}),
    ],0)[0]
    prior=digest(d)
    res=query(d,dict(query=name,id='p',**args))
    result_rules=res[0]['rules'] if name=='guidance' else res['changes']['rules']['before']
    result_rules['use'].append('Other')
    print(name,'source retained',prior==digest(d))

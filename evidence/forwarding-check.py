"""Release check. From Lattice run python3 -B evidence/forwarding-check.py."""
from collections import deque
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from core.workspace import View,apply
from core.document import blank,encoded
from core.web import forwarders
from core.sample import sample

def examine(doc):
    original=encoded(doc)
    compares=capped=historical=0
    for name in [None]+[lock['name'] for lock in doc['locks']]:
        view=View(doc,name)
        expected={key:[] for key in view.index}
        # Independent traversal from each selected root in citation direction.
        for source,version in view.heads.items():
            first=(source,version)
            queue=deque([(first,0)])
            seen={first}
            while queue:
                key,d=queue.popleft()
                if d:expected[key].append((d,source,version))
                for link in view.index[key]['links']:
                    child=(link['to'],link['version'])
                    if link['propagate'] and child not in seen:
                        queue.append((child,d+1))
                        seen.add(child)
        for key,rows in expected.items():
            ans=forwarders(view,view.index[key])
            assert ans['count']==len(rows),(key,name,rows,ans)
            assert [(r['depth'],r['id'],r['version']) for r in ans['examples']]==sorted(rows)[:10]
            assert all(view.index[r['id'],r['version']]['title']==r['title'] for r in ans['examples'])
            compares+=1
            capped+=len(rows)>10
            historical+=bool(rows) and key[1]!=view.heads.get(key[0])
    assert encoded(doc)==original
    print('exact revision and selection pairs',compares,'over ten recipients',capped,'historical with callers',historical,flush=True)
    return compares,capped,historical

def snapshot(seed):
    ops=[dict(op='create',id='protocol',title='Rule',kind='Protocol')]
    ops+=[dict(op='create',id='core',title='Evidence',links=[dict(to='protocol',propagate=bool(seed&1))])]
    for i in range(14):
        ops.append(dict(op='create',id='s'+str(i),title='Source '+str(i),links=[dict(to='core',propagate=i>2 or bool(seed&2))]))
    ops.append(dict(op='create',id='bridge',title='Bridge',links=[dict(to='s'+str(i),propagate=bool(seed&(1<<(i%5)))) for i in range(14)]))
    ops.append(dict(op='revise',id='core',links=[dict(to='bridge',propagate=bool(seed&32))]))
    return apply(blank('Release'),ops,0)[0]
n,k,h=map(sum,zip(*(examine(snapshot(i)) for i in range(64))))
assert k and h
print('Synthetic totals',n,k,h)
examine(json.loads(Path('examples/notebook.json').read_bytes()))
for name in ('nine-knocks','archipelago'):
    print(name,flush=True)
    doc=sample(name)
    assert len(doc['revisions'])=={'nine-knocks':18,'archipelago':2069}[name]
    examine(doc)

"""Fresh graph oracle. Run from a built checkout with Python 3.11+."""
import random
from collections import deque, Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from core.document import blank,digest,Fault
from core.workspace import apply,View
from core.query import packet
from core.handoff import check_packet
from core.temporal import slice_graph,indexed_world


def oracle(initial, children):
    d = dict.fromkeys(initial,0)
    queue=deque(d)
    while queue:
        item=queue.popleft()
        for k in children(item):
            if k not in d:
                d[k]=d[item]+1
                queue.append(k)
    return d


def author(rng):
    stamp=lambda:'2026-12-26T00:00:00Z'
    d=blank('Trial')
    ids=['r%02d'%i for i in range(rng.randint(5,18))]
    d=apply(d,[dict(op='create',id=i,title=i) for i in ids],0,stamp)[0]
    for phase in range(3):
        ops=[]
        for i in rng.sample(ids,len(ids)):
            a=rng.choice([-10**9,-7,-3,0])
            b=rng.choice([0,1,8,10**9])
            ops.append(dict(op='revise',id=i,kind=rng.choice(['Note','Protocol','Note']),role=rng.choice(['Seed','Active','Catalyst']),
                links=[dict(to=rng.choice(ids),type=str(j),propagate=bool(rng.randrange(2)), version=rng.randint(1,phase+1)) for j in range(rng.randint(0,6))],
                components=[{'type':'lattice/time/v1','start':a,'end':b}] if rng.randrange(2) else []))
        ops.extend(dict(op='select',id=i,version=rng.randint(1,phase+2)) for i in rng.sample(ids,len(ids)//3))
        ops.extend(dict(op='canon',id=i,chosen=bool(rng.randrange(2))) for i in rng.sample(ids,len(ids)//2))
        ops.append(dict(op='lock',name=str(phase)))
        d=apply(d,ops,phase+1,stamp)[0]
    return d


def check(doc,stats,rng):
    index={(r['id'],r['version']):r for r in doc['revisions']}
    initial=digest(doc)
    for state in [*doc['locks'],doc]:
        lock=state['name'] if state is not doc else None
        v=View(doc,lock)
        rows={i:index[i,n] for i,n in state['heads'].items()}
        adj={k:[e['to'] for e in r['links']] for k,r in rows.items()}
        direct={k for k,row in rows.items() if any(e['version']!=rows[e['to']]['version'] or e['to'] in state['unsettled'] for e in row['links'])}
        dist={i:oracle([i],adj.__getitem__) for i in rows}
        graph=v.graph()
        for n in graph['nodes']:
            k=n['id']
            assert n['cycle']==any(k in dist[c] for c in adj[k])
            assert n['risk']==min([1+dist[k][j] for j in direct & dist[k].keys()] or [0])
            assert n['incoming']==sum(a.count(k) for a in adj.values())
            assert n['outgoing']==len(adj[k])
            stats['heads']+=1
            root=(k,rows[k]['version'])
            def exact(p):
                return [(e['to'],e['version']) for e in index[p]['links']]
            def forwards(p):
                return [(e['to'],e['version']) for e in index[p]['links'] if e['propagate']]
            truth=oracle([root],exact)
            t=v.trace(k)
            assert {(x['id'],x['version']):x['depth'] for x in t}==truth
            paths=oracle([root],forwards)
            prot={root:0} if rows[k]['kind']=='Protocol' else {}
            for p,d in paths.items():
                for target in exact(p):
                    if index[target]['kind']=='Protocol':
                        prot[target]=min(prot.get(target,10**9),d+1)
            assert {(x['id'],x['version']):x['depth'] for x in v.trace(k,guidance=True)}==prot
            stats['traced']+=len(t)
        root=rng.choice(list(rows))
        pkt=packet(v,root)
        assert check_packet(pkt,against=doc)['ok']
        stats['packets']+=1
        pkt['output']['body']='Control'
        pkt['sha256']=digest({k:x for k,x in pkt.items() if k!='sha256'})
        assert check_packet(pkt)['ok']
        try:
            check_packet(pkt,against=doc)
        except Fault as e:
            assert e.code=='conflict'
            stats['substitutionsRefused']+=1
        else:
            raise AssertionError('missed source substitution')
    for tick in (-10**9,-8,-7,-4,-3,-1,0,1,2,8,9,10**9):
        stats['ticks']+=1
        visible={k:r for k,r in rows.items() if all(t['start']<=tick<=t['end'] for t in r['components'])}
        adj={k:[e['to'] for e in r['links'] if e['to'] in visible] for k,r in visible.items()}
        direct={k for k,r in visible.items() if any(e['to'] in visible and (e['version']!=visible[e['to']]['version'] or e['to'] in doc['unsettled']) for e in r['links'])}
        expected=[]
        for i,k in enumerate(sorted(rows)):
            if k not in visible:continue
            dist=oracle([k],adj.__getitem__)
            risk=min([dist[x]+1 for x in dist.keys()&direct] or [0])
            expected.append([i,sum(a.count(k) for a in adj.values()),len(adj[k]),len(rows[k]['links'])-len(adj[k]),risk])
        a=indexed_world(v,tick)
        b=slice_graph(doc,tick=tick)
        assert a['activeRows']==expected
        assert [[sorted(rows).index(n['id']),n['incoming'],n['outgoing'],n['outside'],n['risk']] for n in b['nodes']]==expected
        stats['temporalHeads']+=len(expected)
    assert initial==digest(doc)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    rng=random.Random(995512)
    stats=Counter()
    for run in range(100):
        check(author(rng),stats,rng)
    print(dict(stats))

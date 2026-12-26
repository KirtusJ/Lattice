"""Differential test of the non-GUI part of Taylor's Tide. Pass tide.hn and humboldt as arguments."""
from pathlib import Path
import sys, subprocess, hashlib
from collections import Counter
from tempfile import TemporaryDirectory
src=Path(sys.argv[1]).read_bytes()
print('Tide input',hashlib.sha256(src).hexdigest())
exe=Path(sys.argv[2]).resolve()
prefix=src.split(b'\n',1)[1].split(b'fn tide_box(')[0]
harness=b"""
fn probe(path) {
    s = tide_start()
    ok = 1
    for n in 0 .. len(path) { ok = tide_apply(s, path[n] - 1) }
    put(ok, s[0], s[1], s[2], s[3], s[4])
    for i in 0 .. 6 {
        put(tide_status(s,i))
        for j in 0 .. 6 { put(tide_reaches(i,j)) }
        for v in 1 .. s[0][i]+1 { put(tide_value(s,i,v), 0) }
    }
    put(255)
}
fn main(tasks) {
    a = 0
    while a < len(tasks) {
        b = a + 1 + tasks[a]
        probe(tasks[a+1:b])
        a = b
    }
}
"""
edges=((),(),(0,1),(2,),(2,),(3,4))
levels=(82,103,97,80)
reach=[{2,3,4,5},{2,3,4,5},{3,4,5},{5},{5},set()]
init=tuple((tuple(1 for p in parents),) for parents in edges)
def drift(state):
    mismatch={i for i,parents in enumerate(edges) if tuple(len(state[p]) for p in parents)!=state[i][-1]}
    affected=set().union(*(reach[i] for i in mismatch))
    return [1 if i in mismatch else 2 if i in affected else 0 for i in range(6)]
def act(state, i):
    if i==0 and len(state[i])<4: newer=()
    elif i in (2,3,4,5) and drift(state)[i]==1 and all(drift(state)[p]==0 for p in edges[i]):
        newer=tuple(len(state[p]) for p in edges[i])
    else: return state
    return state[:i]+(state[i]+(newer,),)+state[i+1:]
def expected(state,focus,success):
    pins=[bytearray(48),bytearray(48)]
    values=[[],[],[],[],[],[]]
    status=drift(state)
    for i,history in enumerate(state):
        for v,inputs in enumerate(history,1):
            for k in (0,1): pins[k][8*i+v]=inputs[k] if k<len(inputs) else int(v==1)
            prev=[values[p][u-1] for p,u in zip(edges[i],inputs)]
            if i==0: value=f'{levels[v-1]} cm'
            elif i==1: value='90 cm cutoff'
            elif i==2: value='Dune' if int(prev[0].split()[0])>=90 else 'Reef'
            elif i==3: value='Wide angle' if prev==['Dune'] else 'Close-up'
            elif i==4: value='Wide lens' if prev==['Dune'] else 'Macro lens'
            elif prev==['Wide angle','Wide lens']: value='Dune'
            elif prev==['Close-up','Macro lens']: value='Reef'
            else: raise ValueError(prev)
            values[i].append(value)
    out=bytes([success,*map(len,state)])+b''.join(pins)+bytes([focus,len(state[focus])])
    for i,vals in enumerate(values):
        out+=bytes([status[i],*(j in reach[i] for j in range(6))])
        out+=b''.join(v.encode()+b'\0' for v in vals)
    return out
def pack(path): return bytes([len(path),*(i+1 for i in path)])
queue=[(init,2,())]
seen={(init,2)}
probes=[((),expected(init,2,1))]
counts=Counter()
for state,focus,path in queue:
    for i in range(-1,7):
        new=act(state,i)
        ok=new!=state
        counts[i,ok]+=1
        dest=(i or 2) if ok else focus
        seq=path+(i,)
        probes.append((seq,expected(new,dest,ok)))
        if (new,dest) not in seen:
            seen.add((new,dest))
            queue.append((new,dest,seq))
print('unique history sets',len(set(s for s,_ in seen)), 'history+last auto-focus',len(seen),'probes incl. initial',len(probes))
print('accepted',sum(c for (i,ok),c in counts.items() if ok),'rejected',sum(c for (i,ok),c in counts.items() if not ok),sorted(counts.items()))
with TemporaryDirectory(dir='.') as folder:
    prog=Path(folder)/'probe.hn'
    data=Path(folder)/'tasks.dat'
    prog.write_bytes(prefix+harness)
    data.write_bytes(b''.join(pack(s) for s,e in probes))
    out=subprocess.run([exe,'run',prog,data],stdout=subprocess.PIPE,check=True).stdout
    rows=out.split(b'\xff')
    assert len(rows)==len(probes)+1 and rows[-1]==b''
    for (seq,ref),actual in zip(probes,rows):
        assert ref==actual,(seq,ref,actual)
print('OK incl. every older value, all pin bytes, status, reach, auto-focus, return code')

"""Check coverage and integrity of the recorded replay. No subprocess or network."""
from collections import Counter
from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def ensure(value, reason):
    if not value:
        raise ValueError(reason)


def transcripts(blob, index):
    parts = re.split(r'^### ([A-Za-z_0-9-]+)\n',blob,flags=re.M)
    ensure(parts.pop(0) == '', 'unexpected preamble')
    ensure(len(parts) == 2 * len(index), 'wrong number of records')
    for name,digest in index:
        ensure(parts.pop(0)==name,'missing or reordered command')
        data=parts.pop(0)
        if parts:
            ensure(data.endswith('\n\n'), 'missing separator')
            data=data[:-1]
        ensure(sha256(data.encode()).hexdigest()==digest, 'transcript mismatch '+name)


def jobs(stage, expected, failures):
    table = (ROOT/(stage+'.tsv')).read_text(encoding='utf-8')
    rows = list(DictReader(table.splitlines(),delimiter='\t'))
    keys = {(r['suite'],r['case']) for r in rows}
    ensure(len(keys)==len(rows), 'duplicate case within suite')
    ensure(Counter(s for s,t in keys) == expected, 'missing coverage')
    failed = {(r['suite'],r['case']) for r in rows if r['status']!='0'}
    ensure(failed==failures, 'unexpected disposition')
    for r in rows:
        ensure(r['command'] and r['startUTC'] and float(r['wallSeconds'])>=0, 'incomplete observation')
        ensure(re.fullmatch('[0-9a-f]{64}',r['logSHA256']), 'bad digest')
    for suite in expected:
        wanted = [(r['case'],r['logSHA256']) for r in rows if r['suite']==suite]
        if not wanted:
            continue
        file = stage+'-'+suite+'.txt'
        data = (ROOT/file).read_text(encoding='utf-8')
        transcripts(data,wanted)
        negative(transcripts,data+'x',wanted)
        negative(transcripts,data,wanted[1:])
    print(stage,len(rows),'jobs',len(failed),'nonzero')
    return keys


def negative(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('sensitivity control survived')


def races(obj, duration):
    n=obj['rounds']
    stats=obj['stats']
    ensure(obj['seconds']>=duration and n>0, 'incomplete run')
    ensure(stats['oldRootRefused']==n,'old root accepted')
    wins=0
    for mode in ('document','sqlite'):
        tally=lambda op,k: stats.get(mode+'/'+op+'/'+str(k),0)
        a,b = tally('http',200),tally('disk',200)
        ensure(a and b and a==tally('disk',409) and b==tally('http',409),'writer outcomes')
        ensure(tally('read',200)+tally('read',409)==4*(a+b),'read outcomes')
        wins+=a+b
    ensure(wins==n,'wrong aggregate')
    return n


def verify_rounds(file, duration):
    lines = (ROOT/(file+'.ndjson')).read_text(encoding='utf-8').splitlines()
    total = 0
    old = Counter()
    for number, line in enumerate(lines):
        obj = json.loads(line)
        n = obj['rounds']
        last = number == len(lines)-1
        ensure(n >= total and (last or n == total+60), 'skipped progress')
        ensure(last == ('seconds' in obj), 'premature summary')
        stats = obj['stats']
        ensure(Counter(stats) >= old, 'nonmonotone counter')
        for mode, count in [('sqlite',(n+1)//2), ('document',n//2)]:
            ensure(sum(stats.get(f'{mode}/{k}/200',0) for k in ['disk','http'])==count,
                   'store split')
        races(obj if last else dict(obj,seconds=0),duration if last else 0)
        total, old = n, Counter(stats)
    ensure(total>0, 'empty soak')
    negative(races,dict(obj,rounds=total+1),duration)
    negative(races,dict(obj,seconds=0),duration)
    print(file,total,'writer races,',4*total,'child reads,',obj['seconds'],'seconds')


def suites():
    full = dict(native=30,chromium=25,firefox=25)
    stale_tap = {('native','readerAtlas')}
    incorrect_launch = {('native','historyBudget')}
    control = jobs('v0',full,set())
    for stage in ('v12','v14'):
        ensure(control==jobs(stage,full,stale_tap),'changed control coverage')
    jobs('v15',dict(native=12,chromium=10,firefox=10),incorrect_launch)
    fixed = jobs('v16',dict(native=3,chromium=10,firefox=10),set())
    closure = jobs('closure',dict(native=7,chromium=2,firefox=2),set())
    ensure(stale_tap<=fixed and stale_tap|incorrect_launch<=closure,'no passing follow-up')
    ensure((ROOT/'closure-native.txt').read_text().count('Rejected clean-lock')==1,
           'clean-lock mutation missing')


def main():
    suites()
    overlaps = [json.loads(line) for line in (ROOT/'overlap.ndjson').read_text().splitlines()]
    ensure([len(rows) for rows in overlaps] == [2,3], 'overlap setup')
    for rows in overlaps:
        for i, entry in enumerate(rows):
            expected = ('0 page errors, 0 obstructed cases' if i+1 == len(rows) else
                        '510 viewports, 0 affected, 0 covered centres, 0 pointer interceptions, 0 page errors')
            ensure(entry['status']==0 and entry['output'][-1]==expected, 'overlap incomplete')
    ensure((ROOT/'interrupted.txt').read_text().count('Target crashed')==3, 'interruption record')
    verify_rounds('soak3',1500)
    verify_rounds('soak14',1120)
    print('Checked retained outputs, failures and counterexamples. This cannot attest execution.')


if __name__=='__main__':
    main()

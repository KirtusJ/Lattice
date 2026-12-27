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
        ensure(r['command'] and r['startUTC'] and int(r['wallSeconds'])>=0, 'incomplete observation')
        ensure(re.fullmatch('[0-9a-f]{64}',r['logSHA256']), 'bad digest')
    for suite in expected:
        wanted = [(r['case'],r['logSHA256']) for r in rows if r['suite']==suite
                  and (stage=='final' or r['status']!='0')]
        if not wanted:
            continue
        file = ('' if stage=='final' else 'prior-')+suite+'.txt'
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


def main():
    prior=jobs('prior',dict(native=23,chromium=24,firefox=24),
               {('chromium','transitions'),('firefox','transitions')})
    final=jobs('final',dict(native=30,chromium=25,firefox=25),set())
    ensure(prior <= final,'coverage removed')
    for file,duration in [('soak',1400),('soak54',760)]:
        last=json.loads((ROOT/(file+'.ndjson')).read_text().splitlines()[-1])
        print(file,races(last,duration),'races')
        negative(races,dict(last,rounds=last['rounds']+1),duration)
        negative(races,dict(last,seconds=0),duration)
    print('Retained logs and aggregate controls checked. This does not attest execution.')


if __name__=='__main__':
    main()

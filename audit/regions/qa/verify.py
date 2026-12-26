"""Check the published transcripts against the job ledger and retained counters."""
import csv
import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent


def lines(name):
    return [json.loads(x) for x in (BASE / name).read_text(encoding='utf-8').splitlines()]


def verify():
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    with (BASE/'jobs.tsv').open(encoding='utf-8') as file:
        rows = list(csv.DictReader(file, delimiter='\t'))
    for suite, count in [('native', 21), ('chromium', 22), ('firefox', 22)]:
        selected = [r for r in rows if r['suite'] == suite]
        payload = (BASE/(suite+'.txt')).read_text(encoding='utf-8')
        pieces = re.split(r'^### ([\w-]+)\n', payload, flags=re.M)
        assert not pieces[0] and len(pieces) == 1 + 2*count
        assert len(selected) == len({row['case'] for row in selected}) == count
        for row, name, text in zip(selected, pieces[1::2], pieces[2::2]):
            assert row['case'] == name and row['status'] == '0'
            body = text.rstrip() + '\n'
            assert hashlib.sha256(body.encode()).hexdigest() == row['logSHA256'], name
    assert len(rows) == 65
    for name, duration in [('r5', 2100), ('r14', 720)]:
        final = lines(name+'.ndjson')[-1]
        assert duration <= final['seconds'] and final['rounds'] == duration // 2
        stats = final['stats']
        assert stats['oldRootRefused'] == final['rounds']
        for driver in ('sqlite', 'document'):
            for status in ('200', '409'):
                assert sum(stats[f'{driver}/{role}/{status}'] for role in ('disk', 'http')) == final['rounds']//2
            assert sum(stats[f'{driver}/read/{s}'] for s in ('200', '409')) == 2*final['rounds']
    assert 'seconds' not in lines('r13-incomplete.ndjson')[-1]
    records = lines('longwalk.ndjson')
    assert records[0]['rounds'] == 12 and len(records) == 26
    for i, row in enumerate(records[1:]):
        assert row['requests'] == {'region': 1 + i*256}
        assert row['rows'] == (16 if i%2 else 2)
    census = lines('../census.ndjson')
    assert len(census) == 6 and max(c['depth'] for c in census) == 512
    for path in ('overlap.ndjson', 'later.ndjson'):
        data = lines(path)
        assert len(data) == 3
        for d in data:
            for view in ('fit', 'close'):
                assert len(d[view]) == 120 and all(len(t) == 3 and min(t) >= 0 for t in d[view])
    print('Ledger, transcript hashes, soak counters, walk, census and trace shapes checked.')


if __name__ == '__main__':
    verify()

"""Check paired conditions, count discontinuities, exits and entries separately."""
from pathlib import Path
import json
import sys


def rows(data):
    result = {}
    for line in data.splitlines():
        if not line.startswith('{'):
            name=line.split()[0]
            assert name in ('chromium','firefox')
            continue
        trial = json.loads(line)
        key = (name,trial['delta'],trial.get('flat',False),trial.get('density','auto'),trial.get('enlarged',True))
        assert key not in result and trial['start']==trial['end']
        assert trial['frames']==(240 if trial['delta']==10 else 1200)
        assert trial['over']==sum(trial['byName'].values())
        result[key]=trial
    return result


def report(cases):
    def total(name):
        return sum(r[name] for r in cases)
    return dict(frames=total('frames'), absences=total('missing'),
                maxSelected=round(max(r['maxPrimary'] for r in cases),2),
                jumps=total('over'), paired=total('seenCount'),
                worst=round(max(r['maxError'] for r in cases),2),
                appear=total('appear'), drop=total('drop'))


if __name__=='__main__':
    directory=Path(__file__).resolve().parent
    for suite,size in [('anchors',4),('compare',24)]:
        ref=rows((directory/('prior-'+suite+'.txt')).read_text(encoding='utf-8'))
        assert len(ref)==size
        for edition in ['prior'] + (['v6','v12'] if size==24 else []) + (['v16'] if '--early' not in sys.argv else []):
            current=rows((directory/(edition+'-'+suite+'.txt')).read_text(encoding='utf-8'))
            assert current.keys()==ref.keys()
            print(suite,edition,report(list(current.values())))
            if edition=='v16':
                assert all(r['missing']==0 and r['maxPrimary']<=30 for r in current.values())

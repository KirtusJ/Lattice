"""Qualification controls for check.py. Same arguments. Run in the validator directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,subprocess
src=Path(sys.argv[1]).read_text()
for label,old,new,should_pass in [
    ('unedited','data TIDE_CM','data TIDE_CM',True),
    ('same result, equivalent comparison','return head != pin','return pin != head',True),
    ('silent repin','s[0][i] = v','s[0][i] = v if i == 0 { s[1][16 + s[0][2]] = v }',False),
    ('drop indirect warnings','risk = 2','risk = 0',False),
    ('drop upstream guard','if p >= 0 and tide_status(s, p) { return 0 }','if 0 { return 0 }',False),
    ('corrupt old camera pin','s[0][i] = v','s[0][i] = v if i == 2 { s[1][17] = s[0][0] }',False),
    ('drop transitive impact','or tide_reaches(a, p)','or 0',False),
    ('judge heads by side of threshold','return head != pin','return head != pin and not (head == 3 and pin == 2)',False),
    ('wrong units','52 67 61 50','34 43 3d 32',False)
]:
    if src.count(old)!=1: raise ValueError(old)
    with TemporaryDirectory(dir='.') as d:
        target=Path(d)/'tide.hn'
        target.write_text(src.replace(old,new))
        r=subprocess.run([sys.executable,Path(__file__).with_name('check.py'),target,sys.argv[2]],capture_output=True)
        result='accepted' if not r.returncode else 'rejected' if b'AssertionError: (' in r.stderr else 'error'
        print(label,result)
        if result!=('accepted' if should_pass else 'rejected'): raise AssertionError(r)

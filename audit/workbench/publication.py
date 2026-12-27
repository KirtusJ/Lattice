"""Check printable guides, navigation, references and worked examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote
import json
import re
import shlex
import subprocess
import sys

import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'audit/virgo/guide'))
import rendered  # noqa: E402

CURRENT = 'https://github.com/KirtusJ/Lattice'
OLD = re.compile(r'(?i)(?:1\.0\.0-alpha|\balpha[. ]\d|\brelease candidate\b|\bRC3\b)')


def book(kind, count, index):
    pdf = fitz.open(ROOT / 'docs' / f'Lattice-{kind}.pdf')
    assert len(pdf) == len(pdf.get_toc()) == count
    assert [r[2] for r in pdf.get_toc()] == list(range(1, count+1))
    for i, page in enumerate(pdf):
        body = page.get_text()
        assert len(body.strip()) > 90 and not OLD.search(body)
        assert '\ufffd' not in body and 'Lattice' in body
        assert page.get_pixmap().width == 612
        assert all(page.rect.contains(fitz.Rect(word[:4])) for word in page.get_text('words'))
        assert all('Inter-' in f[3] or 'PlexMono' in f[3] for f in page.get_fonts())
        assert all(pdf.extract_font(f[0])[3] for f in page.get_fonts())
        targets = []
        for link in page.get_links():
            assert page.rect.contains(link['from'])
            if 'page' in link:
                targets.append(int(link['page']) + (1 if link['kind'] == fitz.LINK_GOTO else 0))
            else:
                url = link['uri']
                if url != CURRENT:
                    prefix = CURRENT+'/blob/main/'
                    assert url.startswith(prefix), url
                    target = (ROOT / unquote(url[len(prefix):])).resolve()
                    assert target.is_relative_to(ROOT) and target.is_file(), url
        assert targets == ([1] if i else index), (i, targets)
    print(kind, count, 'pages with embedded fonts, navigation and bounded text')


def rehearsal():
    with TemporaryDirectory() as tmp:
        def call(args, data=None):
            return json.loads(subprocess.check_output([ROOT/'lattice', *args], input=data, cwd=tmp, timeout=20))

        for name in ('README.md', 'docs/work.md'):
            body = (ROOT / name).read_text(encoding='utf-8')
            scripts = [b for b in re.findall(r'```sh\n(.*?)\n```', body, re.S)
                       if 'init --sample first-light' in b]
            assert len(scripts) == 1
            for command in scripts[0].splitlines():
                binary, *args = shlex.split(command)
                assert binary == './lattice' and args[0] == '--db'
                assert args[1] in ('light.sqlite', 'opening.sqlite')
                assert args[2] in ('init', '--pretty')
                result = call(args)
            assert [j['outcome'] for j in result['judgments']] == ['Disagree']
        guide = (ROOT/'docs/integration.md').read_text(encoding='utf-8')
        finding = guide.split('### Write a bound assessment')[1].split('```json')[1].split('```')[0]
        json.loads(finding)
        db = ['--db', 'light.sqlite']
        call(db+['apply', '-'], finding.encode())
        context = call(db+['review-context', 'send'])
        packet = call(db+['packet', 'send'])
        assert {j['outcome'] for j in context['judgments']} == {'Revisit', 'Disagree'}
        assert context['packetSha256'] == packet['sha256']
        print('Two command sequences and the documented judgment resolved on disposable files')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    book('Overview', 6, [2, 4, 6])
    book('Specification', 10, [2, 5, 8])
    names = rendered.guides(ROOT) + ['CONTRIBUTING.md','CHANGELOG.md','brand/README.md',
            'evidence/README.md','audit/README.md','runtime/README.md','schemas/README.md']
    for name in names:
        if not name.startswith('audit/'):
            assert not OLD.search((ROOT/name).read_text(encoding='utf-8')), name
    rendered.check_links(ROOT, names)
    rehearsal()

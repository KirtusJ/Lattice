"""Enumerate RC3 star contacts, then exercise the inspector through visible UI controls."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys

from playwright.sync_api import sync_playwright


HUB = 'n00000'
EXPECTED = [(1, 5), (10, 11), (10, 12), (22, 28), (23, 28),
            (29, 28), (31, 36), (32, 36), (38, 36)]
# Extend only the return value of mesh/geometry.js in memory. Reuse its exact
# samples, endpoint assignments, nonempty text boxes and inclusive predicate.
EXTRA = """
  const contacts=[]
  for(const {a,b,pts} of lines)for(const n of labels)if(unrelated(n,a,b)){
    const p=pts.find(pt=>inside(n.label,pt))
    if(p){
      const {left,top,right,bottom}=n.label
      contacts.push({source:a.id,target:b.id,caption:n.id,
                     firstSample:[p.x,p.y].map(round),box:[left,top,right,bottom].map(round)})
    }
  }
  return {contacts,metrics,edges,ids:"""


def equal(observed, expected, what):
    if observed != expected:
        raise ValueError(f'{what} expected {expected!r}, observed {observed!r}')
    return observed


def measure(page, mesh, doc, result):
    m = mesh.inspect(page, 'star', doc, HUB)
    result['geometry'] = m
    original = page.evaluate(mesh.GEOMETRY)
    marker = 'return {metrics,edges,ids:'
    equal(mesh.GEOMETRY.count(marker), 1, 'geometry return sites')
    extended = page.evaluate(mesh.GEOMETRY.replace(marker, EXTRA))
    contacts = extended.pop('contacts')
    equal(extended, original, 'original geometry after adding identifiers')
    equal(len(contacts), m['labelHits'], 'enumerated contact count')
    mesh.check('default star subset', (m['vertices'], m['wires'], m['shownLabels']) == (40, 39, 40))
    found = sorted((c['source'], c['target'], c['caption']) for c in contacts)
    expected = [(f'n{i:05d}', HUB, f'n{j:05d}') for i, j in EXPECTED]
    mesh.check('different RC3 contact set', found == expected)
    return contacts


def trace(page, records, source, log):
    row, hub = records[source], records[HUB]
    panel = page.locator('#panel[aria-busy=false]')
    button = lambda name: panel.get_by_role('button', name=name, exact=True)

    def selected(record):
        panel.get_by_role('heading', name=record['title'], exact=True).wait_for()
        stamp = panel.locator('.stamp').inner_text().split(' · ')[-1]
        version = panel.locator('.meta .mono').inner_text()
        pressed = page.locator('.vertex[aria-pressed=true]').evaluate_all('els=>els.map(e=>e.dataset.node)')
        equal(pressed, [record['id']], 'selected graph ID')
        equal([stamp, version], [record['id'], 'v' + str(record['version'])], 'visible inspector identity')
        log['visited'].append(stamp + ' ' + version)

    def follow(record, relation):
        name = f"{record['title']} cites-0 v{record['version']}"
        b = button(name)
        attrs = b.evaluate('el=>[el.dataset.relation,el.dataset.id,el.dataset.version]')
        equal(attrs, [relation, record['id'], str(record['version'])], 'relation direction, ID and revision')
        log[relation] = equal(' '.join(b.inner_text().split()), name, 'relation text')
        b.click()
        selected(record)

    # The oracle knows which vertex to start from. Click its actual canvas
    # coordinates, then use only named inspector controls to follow links.
    vertex = page.get_by_role('button', name=f"{row['title']}, {row['role']}, version 1", exact=True)
    equal(vertex.locator('text').text_content(), row['title'], 'rendered caption')
    core = vertex.locator('.core').bounding_box()
    page.mouse.click(core['x'] + core['width']/2, core['y'] + core['height']/2)
    selected(row)
    equal(panel.locator('.rel').count(), 1, 'one source relation')
    follow(hub, 'inputs')

    # Page 1 contains 1–25. All other measured visible sources are on page 2.
    pager = panel.locator('[data-anchor=uses] span')
    log['pages'] = [equal(pager.inner_text(), '1–25 / 4999', 'first reverse range')]
    if int(source[1:]) > 25:
        button('Next').click()
        log['pages'].append(equal(pager.inner_text(), '26–50 / 4999', 'next reverse range'))
    follow(row, 'uses')
    button('Payload').click()
    payload = json.loads(panel.locator('pre').inner_text())
    equal(payload, row, 'returned source snapshot including complete typed pin list')
    log['links'] = payload['links']
    button('Details').click()
    panel.locator('.stamp').wait_for()
    follow(hub, 'inputs')
    log['ok'] = True


def run(mesh, browser, result):
    doc = mesh.mesh(5000, 'path')
    doc['name'] = 'star 5000'
    for row in doc['revisions'][1:]:
        row['links'][0]['to'] = HUB
    records = {r['id']: r for r in doc['revisions']}
    with mesh.server(doc) as (url, _), mesh.session(browser, url, 'star') as (page, _):
        result['contacts'] = measure(page, mesh, doc, result)
        captions = sorted({c['caption'] for c in result['contacts']})
        result['captionChecks'] = [{'source': key} for key in captions]
        for group in ['contacts', 'captionChecks']:
            for item in result[group]:
                item.update(visited=[], ok=False)
                try:
                    trace(page, records, item['source'], item)
                except Exception as exc:
                    mesh.FAILURES.append(f"{group} {item['source']} {item.get('caption','')}: {exc}")
        result['distinctWires'] = len({(c['source'], c['target']) for c in result['contacts']})
        result['distinctCaptions'] = len(captions)
        result['completed'] = {k: sum(item['ok'] for item in result[k]) for k in ['contacts', 'captionChecks']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--chromium', help='Executable path. Default is Playwright Chromium.')
    args = parser.parse_args()
    root = args.project.resolve()
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root/'audit/mesh'))
    import replay as mesh
    mesh.PROJECT = root
    files = ['audit/mesh/' + f for f in ('fixtures.py', 'replay.py', 'geometry.js', 'regressions.py')]
    files += ['build/layout.hb', 'build/view.hb', 'backend/build/liblattice.so', 'core/render.py',
              'core/web.py', 'frontend/assets/app.js', 'frontend/assets/actions.js',
              'frontend/assets/mesh.js', 'frontend/assets/app.css']
    result = dict(platform=platform.system() + ' ' + platform.machine(), python=platform.python_version(),
                  playwright=importlib.metadata.version('playwright'), viewport=mesh.VIEWPORTS[2],
                  theme='dark', reducedMotion=True, limit=40, browserArgs=mesh.ARGS,
                  sha256={k: hashlib.sha256((root/k).read_bytes()).hexdigest() for k in files})
    with sync_playwright() as tool:
        browser = tool.chromium.launch(executable_path=args.chromium, args=mesh.ARGS)
        try:
            result['chromium'] = browser.version
            run(mesh, browser, result)
        except Exception as exc:
            mesh.FAILURES.append(f'run: {exc}')
        finally:
            browser.close()
    result['failures'] = mesh.FAILURES
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(mesh.FAILURES))


if __name__ == '__main__':
    sys.exit(main())

"""Selected metric components → one frame, without layout, stretching or inference."""
from base64 import b64encode
from hashlib import sha256
import math
from .document import digest, encoded, fields, label, number, require, VERSION
from .render import ROOT, native
from .workspace import View

TAG = 'lattice/metric/v1'
UNITS = ('mm', 'cm', 'm', 'km', 'au', 'ly', 'pc', 'kpc', 'Mpc')
LIMIT = 4096
ASSETS = ROOT / 'frontend' / 'assets'


def available(view):
    return any(c.get('type') == TAG for k, n in view.heads.items()
               for c in view.index[k, n]['components'])


def scalar(x):
    return type(x) in (float, int) and math.isfinite(x) and abs(x) <= 1e12


def spatial(x):
    return scalar(x) and (x == 0 or abs(x) >= 1e-12)


def project(doc, lock=None):
    view = View(doc, lock)
    points = []
    frame = None
    for key in view.keys:
        r = view.get(key)
        items = [c for c in r['components'] if c.get('type') == TAG]
        if not items:
            continue
        require(len(items) == 1, 'Only one metric per revision', key)
        require(len(points) < LIMIT, 'Atlas limit is 4,096 placed records. Use Field for large graphs.')
        c = items[0]
        fields(c, 'type space unit frame xyz radius measure source priority', key)
        unit = label(c['unit'], key)
        require(c['space'] in ('physical', 'coordinates'), 'Choose physical or coordinates', key)
        require(unit in (UNITS if c['space'] == 'physical' else ('u',)), 'Unknown unit for this space', key)
        current = (c['space'], unit, label(c['frame'], key))
        require(frame is None or current == frame, 'Mixed frames or units. Convert before combining.', key)
        frame = current
        xyz, rad = c['xyz'], c['radius']
        require(type(xyz) is list and len(xyz) == 3 and all(map(spatial, xyz)), 'Expected 3 coordinates, each zero or magnitude 1e-12 to 1e12', key)
        require(rad is None or (spatial(rad) and rad > 0), 'Use a radius from 1e-12 to 1e12 or null', key)
        require(number(c['priority'], key, 0) <= 100, 'Use a priority from 0 through 100', key)
        # Only expose short scalar metadata from an explicit allow list.
        info = {k: r['facts'][k] for k in (
            'ra_deg','dec_deg','distance_kpc','distance_minus_kpc','distance_plus_kpc',
            'distance_stat_kpc','distance_sys_kpc','radius_minus_kpc','radius_plus_kpc',
            'list','lvdb_key','size_ref','distance_ref') if k in r['facts'] and
            (scalar(r['facts'][k]) or (type(r['facts'][k]) is str and len(r['facts'][k]) <= 160))}
        points.append(dict(id=key, title=r['title'], version=r['version'], kind=r['kind'],
                           xyz=list(xyz), radius=rad, measure=label(c['measure'], key),
                           source=label(c['source'], key), priority=c['priority'], info=info,
                           body=r['body'][:800], clipped=len(r['body']) > 800, unsettled=key in view.unsettled))
    require(frame is not None, 'No selected records contain lattice/metric/v1.')
    graph = view.graph()
    risks = {n['id']: n['risk'] for n in graph['nodes']}
    for p in points:
        p['risk'] = risks[p['id']]
    points.sort(key=lambda p: (-p['priority'], p['id']))
    return dict(format='lattice/atlas/v1', version=VERSION, snapshot=digest(doc),
                name=doc['name'], lock=lock, space=frame[0], unit=frame[1], frame=frame[2],
                omitted=len(view.keys)-len(points), points=points)


def b64(data):
    return b64encode(data).decode('ascii')


def offline(data):
    """Self-contained atlas. No workspace text interpreted as markup or code."""
    shell = native('atlas', b'').decode()
    css = (ASSETS/'atlas.css').read_text(encoding='utf-8')
    js = '\n;\n'.join((ASSETS/name).read_text(encoding='utf-8') for name in ('plane.js', 'places.js', 'atlas.js'))
    for font in ('inter','plex'):
        css = css.replace('/'+font+'.woff2', 'data:font/woff2;base64,' + b64((ASSETS/(font+'.woff2')).read_bytes()))
    notices = [ROOT/'LICENSE', *sorted(ASSETS.glob('LICENSE-*'))]
    licenses = '\n\n'.join(p.read_text(encoding='utf-8') for p in notices)
    require('-->' not in licenses and '</script' not in js.lower(), 'Check embedded assets')
    policy = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; "
              "base-uri 'none'; form-action 'none'; script-src 'sha256-" + b64(sha256(js.encode()).digest()) + "'")
    assets = ("<meta http-equiv=\"Content-Security-Policy\" content=\"" + policy + "\">"
              "<meta name='atlas-packet' content='" + b64(encoded(data)) + "'>"
              "<style>" + css + "</style><!--" + licenses + "-->")
    start, end = shell.index('<!--assets-->'), shell.index('<!--end-->')
    return (shell[:start] + assets + shell[end:].replace('</body>', '<script>'+js+'</script></body>')).encode()

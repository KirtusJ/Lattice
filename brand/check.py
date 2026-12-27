"""Contrast of opaque role and control inks, from the application's own source."""
from pathlib import Path
import re

ASSETS = Path(__file__).resolve().parents[1] / 'frontend/assets'


def luminance(color):
    if len(color) == 4:
        color = '#'+''.join(c*2 for c in color[1:])
    rgb = (x/255 for x in bytes.fromhex(color[1:]))
    linear = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in rgb]
    return sum(weight*x for weight, x in zip([.2126, .7152, .0722], linear))


for file, roles, papers in [('app', 'seed active catalyst', 'map panel'),
                            ('atlas', 'sun violet blue ink muted', 'sky sky2 paper')]:
    css = (ASSETS/(file+'.css')).read_text(encoding='utf-8')
    for mode, block in zip(['dark', 'light'], re.findall(r'[^{}]*\{([^{}]*--ink:#[^{}]+)\}', css)[:2], strict=True):
        colors = dict(re.findall(r'--([a-z0-9]+):(#[a-fA-F0-9]{3,6})', block))
        ratios = []
        for role in roles.split():
            for bg in papers.split():
                a,b = sorted(luminance(colors[k]) for k in (role,bg))
                ratios.append(((b+.05)/(a+.05),role,bg))
        assert min(ratios)[0] >= 4.5, min(ratios)
        print(file,mode,len(ratios),'pairs. Minimum %.2f, %s on %s' % min(ratios))

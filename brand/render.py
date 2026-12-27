"""Draw an axonometric model of three selections and its projection as the Lattice mark."""
from base64 import b64encode
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "frontend/assets"
# A path through three revisions. Structure stays fixed. A different input
# joins the selected path on each layer. Geometry here is a model, not data.
PATHS = [
    [(0, 3), (1, 3), (2, 2), (3, 1), (4, 2)],
    [(0, 2), (1, 1), (2, 2), (3, 3), (4, 2)],
    [(0, 2), (1, 1), (2, 2), (3, 1), (4, 1)],
]
W, H = 1600, 492


def pt(i, j, k):
    return (1160 + 79*(i-2) - 62*(j-2), 251 + 21*(i-2) + 29*(j-2) - 104*(k-1))


def pos(*t):
    return ','.join(map(str, pt(*t)))


def diagram(night):
    paper, field, ink, copy, rail, dot, live, cyan, iris, amber = (
        ('#070a11','#102037','#f3f5fb','#bacde8','#6b98cd','#95b9ff','#65b5ff','#5ae4ef','#ceafff','#ffcd87')
        if night else
        ('#f9fbff','#dce9fb','#101d36','#32476b','#507cae','#3a629e','#1153b2','#006373','#7031a1','#ab5100'))
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           '<defs><radialGradient id="sky" cx="74%" cy="50%" r="60%">',
           f'<stop stop-color="{field}"/><stop offset="1" stop-color="{paper}"/></radialGradient>',
           '<radialGradient id="pool"><stop stop-color="#fbae60" stop-opacity=".26"/>',
           '<stop offset="1" stop-color="#f6b156" stop-opacity="0"/></radialGradient>']
    for i, c in enumerate([live, cyan, iris, amber, dot]):
        svg.append(f'<radialGradient id="s{i}" cx="32%" cy="25%" r="81%">'
                   f'<stop stop-color="#fff"/><stop offset=".38" stop-color="{c}"/>'
                   f'<stop offset="1" stop-color="{c}" stop-opacity=".28"/></radialGradient>')
    svg.append('</defs><rect width="100%" height="100%" fill="url(#sky)"/>')
    # Registration marks for the larger imaginary lattice beyond the cut.
    for i in range(-4, 9):
        for j in range(-4, 9):
            x,y=pt(i,j,1)
            if x>705 and (i<0 or j<0 or i>4 or j>4):
                svg.append(f'<path d="M{x-3},{y}h6m-3,-3v6" stroke="{rail}" opacity=".38"/>')

    def line(a,b,color=rail,width=1.2,opacity=.52,extra=""):
        svg.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
                   f'stroke="{color}" stroke-width="{width}" opacity="{opacity}" {extra}/>')

    for k,nodes in enumerate(PATHS):
        corners = ' '.join(pos(i,j,k) for i,j in ((0,0),(4,0),(4,4),(0,4)))
        svg.append(f'<polygon fill="{rail}" fill-opacity=".055" points="{corners}"/>')
        for i in range(5):
            line(pt(i,0,k),pt(i,4,k),width=1.65 if i in (0,4) else 1,opacity=.4+.09*k)
            line(pt(0,i,k),pt(4,i,k),width=1.65 if i in (0,4) else 1,opacity=.4+.09*k)
            if k:
                for j in range(5):
                    if i==j==2:
                        line(pt(i,j,k-1),pt(i,j,k),amber,2.5,1)
                    elif i%2==j%2==0:
                        line(pt(i,j,k-1),pt(i,j,k),dot,1.45,.62)
                    else:
                        line(pt(i,j,k-1),pt(i,j,k),rail,.9,.33,'stroke-dasharray="3 5"')
        for a,b in zip(nodes,nodes[1:]):
            line(pt(*a,k),pt(*b,k),[iris,live,cyan][k],3.1,1)
        for i in range(5):
            for j in range(5):
                x,y=pt(i,j,k)
                center=(i,j)==(2,2)
                special=(i,j) in nodes
                g=3 if center else [2,0,1][k] if special else 4
                color=[live,cyan,iris,amber,dot][g]
                r=14 if center else 9 if special else 4 if i%2==j%2==0 else 2.8
                if center:
                    svg.append(f'<circle cx="{x}" cy="{y}" r="64" fill="url(#pool)"/>'
                               f'<circle cx="{x}" cy="{y}" r="22" fill="none" stroke="{amber}" stroke-width="1.6"/>')
                svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{paper}"/>'
                           f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#s{g})" stroke="{color}" stroke-width="1.1"/>')
    svg.append(f'<g transform="translate(90,126) scale(3.05)" stroke="{live}" stroke-width="2.1" fill="none" stroke-linejoin="round">'
               '<path d="m18 2 14 8v16l-14 8-14-8V10zM4 10l14 8 14-8M18 18v16"/><path d="M11 6v15l14 9M25 6v15L11 30"/>'
               f'<circle cx="18" cy="18" r="3.5" fill="{amber}" stroke="none"/></g>'
               f'<text font-family="Inter" font-size="134" font-weight="625" x="228" y="231" fill="{ink}" letter-spacing="-7.5">Lattice</text>'
               f'<text font-family="Inter" font-size="36" font-weight="440" letter-spacing="-.9" x="97" y="313" fill="{copy}">Trace a decision through space and time.</text></svg>')
    return ''.join(svg)


def main():
    font = b64encode((ASSETS/'inter.woff2').read_bytes()).decode()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("LATTICE_CHROMIUM"),
                                     args=["--no-sandbox","--disable-gpu"])
        page = browser.new_page(viewport=dict(width=W,height=H))
        for night in (True, False):
            page.set_content('<meta charset="utf-8"><style>body{margin:0}@font-face{font-family:Inter;'
                             f'src:url(data:font/woff2;base64,{font});font-weight:100 900}}</style>'+diagram(night))
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.fonts.check('625 134px Inter')")
            page.screenshot(path=HERE/("night.png" if night else "day.png"))
        browser.close()


if __name__ == "__main__":
    main()

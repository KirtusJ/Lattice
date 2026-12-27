"""Exercise the published Virgo example and optionally save three guide images."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def verify(browser, folder):
    p = browser.new_page(viewport=dict(width=1480, height=950), reduced_motion='reduce')
    errors = []
    p.on('pageerror', lambda e: errors.append(e.message))
    p.on('request', lambda r: errors.append('unexpected network') if not r.url.startswith(('file:', 'data:')) else None)
    p.goto(Path('docs/example/Virgo.html').resolve().as_uri())
    p.evaluate('document.fonts.ready')
    find = p.locator
    click = p.click

    def settled():
        p.evaluate('async()=>{for(let i=0;i<4;i++)await new Promise(requestAnimationFrame)}')

    def save(name):
        p.mouse.move(0, 0)
        settled()
        if folder is None:
            return
        folder.mkdir(exist_ok=True, parents=True)
        data = p.screenshot(path=folder/(name+'.png'))
        print(name, sha256(data).hexdigest())

    def lookup(key, measure=False):
        click('#compare' if measure else '#find')
        find('#query').fill(key)
        find('#query').press('Enter')
        expect(find('#box')).to_be_hidden()
        settled()

    expect(find('#meta')).to_have_text('1458 placed · 0 unplaced')
    expect(find('#title')).to_have_text('Milky Way')
    save('virgo')
    # Discover the two shortcuts by title and through search.
    click('#find')
    find('#query').fill('Virgo Cluster')
    find('#matches button').first.click()
    expect(find('#groupQuery')).to_have_value('Virgo Cluster')
    find('#groupQuery').press('Enter')
    expect(find('#title')).to_have_text('M87 (NGC 4486)')
    click('#isolate')
    expect(find('#status')).to_contain_text('161 / 161')
    save('m87')
    lookup('mw', True)
    expect(find('#isolate')).to_be_disabled()
    expect(find('#status')).not_to_contain_text('Isolated')
    expect(find('#distance')).to_have_text('16,519 kpc')
    click('#clear')
    click('#overview')
    find('#shortcuts button', has_text='Local Group').click()
    expect(find('#identity')).to_have_text('mw · v1')
    click('#closeup')
    expect(find('#radius')).to_have_text('5.75 kpc')
    click('#overview')
    lookup('pgc_39718')
    lookup('pgc_41729', True)
    click('#two')
    find('#plane').select_option('yz')
    click('#theme')
    expect(find('#distance')).to_have_text('9,756.7 kpc')
    expect(find('#projected')).to_contain_text('Y–Z  6.6811 kpc')
    save('projection')
    click('#three')
    expect(find('#distance')).to_have_text('9,756.7 kpc')
    click('#two')
    find('#plane').select_option('xz')
    expect(find('#distance')).to_have_text('9,756.7 kpc')
    expect(find('#flatNote')).to_contain_text('No flat map')
    assert not errors, errors
    print('Groups via search and shortcuts, isolated and cross-list selection, units, YZ loss, return: ok')
    p.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('engine', choices=('chromium', 'firefox'))
    parser.add_argument('--capture', type=Path)
    opt = parser.parse_args()
    with sync_playwright() as pw:
        options = dict(executable_path=os.getenv('LATTICE_CHROMIUM'), args=['--disable-gpu', '--disable-partial-raster']) if opt.engine == 'chromium' else {}
        b = getattr(pw, opt.engine).launch(**options)
        print(opt.engine, b.version)
        verify(b, opt.capture)
        b.close()

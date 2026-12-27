"""Visit both groups by touch and pick a crowded measurement endpoint by mouse."""
import argparse
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def button(page, name):
    return page.get_by_role('button', name=name, exact=True)


def touch_route(page):
    for group, record in [('Virgo Cluster', 'M87 (NGC 4486)'), ('Local Group', 'Milky Way')]:
        button(page, 'Browse groups').tap()
        button(page, re.compile('^' + group + ' · ')).tap()
        expect(page.locator('aside h2')).to_have_text(record)
        print('touch', group, '->', record)
    button(page, 'Close up').tap()
    expect(page.locator('aside')).to_contain_text('5.75 kpc')


def ruler(page):
    button(page, 'Virgo Cluster').click()
    panel = page.locator('aside')
    expect(panel).to_contain_text('pgc_41361 · v1')
    button(page, 'Isolate').click()
    expect(page.locator('footer')).to_contain_text('161 / 161')
    button(page, 'Show all').click()
    button(page, 'Measure').click()
    button(page, re.compile('^Milky Way ')).click()
    expect(panel).to_contain_text('16,519 kpc')
    button(page, '2D').click()
    for i, projected in enumerate(('X–Y 16,134', 'X–Z 16,378', 'Y–Z 4,152.7')):
        page.get_by_role('combobox', name='Flat map').select_option(index=i)
        expect(panel).to_contain_text(projected + ' kpc')
        expect(panel).to_contain_text('16,519 kpc')
        print(projected, 'kpc, 3D 16,519 kpc')

    # Centre of the violet Milky Way reticle in the Y–Z view at 1366 × 768.
    # A second centre, Aquarius III, falls within one CSS pixel in this view.
    page.mouse.click(647, 626)
    result = panel.locator('h2').inner_text()
    print('click (647, 626) ->', result)
    assert result == 'Milky Way', result
    expect(panel).to_contain_text('Milky Way (mw · v1) ↔ M87 (NGC 4486) (pgc_41361 · v1)')
    expect(panel).to_contain_text('16,519 kpc')
    print('reversed endpoints, 3D 16,519 kpc')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('engine', choices=['chromium', 'firefox'])
    parser.add_argument('html', type=Path, nargs='?', default=Path('docs/example/Virgo.html'))
    args = parser.parse_args()
    with sync_playwright() as pw:
        options = {'executable_path': os.getenv('LATTICE_CHROMIUM')} if args.engine == 'chromium' else {}
        browser = getattr(pw, args.engine).launch(**options)
        print(args.engine, browser.version)
        errors = []
        for test, width, height in [(touch_route, 390, 844), (ruler, 1366, 768)]:
            page = browser.new_page(viewport={'width': width, 'height': height},
                                    has_touch=test is touch_route, reduced_motion='reduce')
            page.on('pageerror', lambda e: errors.append(e.message))
            page.goto(args.html.resolve().as_uri())
            page.evaluate('document.fonts.ready')
            test(page)
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == '__main__':
    main()

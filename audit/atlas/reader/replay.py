#!/usr/bin/env python3
"""Replay reader tasks on a local Local Group Atlas. No app internals or network.
Example: python replay.py sky.html --out captures
Requires Python 3.10+, Playwright with aria_snapshot, and Chromium. Optional
LATTICE_CHROMIUM points to a local executable. Coordinates replay one viewport.
Print the observed states so changes are visible across revisions.
"""
import argparse
from hashlib import sha256
import math
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('html', type=Path)
parser.add_argument('--out', type=Path, help='Optional directory for screenshots')
args = parser.parse_args()
if args.out:
    args.out.mkdir(parents=True, exist_ok=True)
print('Atlas HTML SHA256', sha256(args.html.read_bytes()).hexdigest())


def open_atlas(browser, width=1440, height=900, touch=False):
    page = browser.new_page(viewport={'width': width, 'height': height},
                            color_scheme='dark', is_mobile=touch,
                            has_touch=touch, offline=True)
    page.set_default_timeout(5000)
    page.goto(args.html.resolve().as_uri())
    page.get_by_role('heading', name='Milky Way').wait_for()
    page.wait_for_timeout(700)
    return page


def capture(page, label):
    page.wait_for_timeout(750)
    if args.out:
        page.screenshot(path=args.out / f'{label}.png')
    panel = page.get_by_role('complementary')
    print(label, '|', panel.get_by_role('heading').first.inner_text(),
          '|', next((s for s in panel.inner_text().splitlines()
                     if 'Projected radius' in s), ''))


def button(page, label):
    return page.get_by_role('button', name=label, exact=True)


def query(page, name):
    page.keyboard.press('Control+a')
    page.keyboard.type(name)
    page.wait_for_timeout(150)
    print('Query', repr(name), page.get_by_role('dialog').inner_text().splitlines()[:4])


def find(page, name):
    page.keyboard.press('/')
    query(page, name)
    page.keyboard.press('Enter')
    page.wait_for_timeout(700)


def source_values(page):
    panel = page.get_by_role('complementary')
    if 'dec deg' not in panel.inner_text():
        panel.get_by_text('Source & values', exact=True).click()
    lines = panel.inner_text().splitlines()
    return {k: float(lines[lines.index(k) + 1])
            for k in ('ra deg', 'dec deg', 'distance kpc', 'distance minus kpc',
                      'distance plus kpc', 'X (kpc)', 'Y (kpc)', 'Z (kpc)')}


def point(record, offset=0.0):
    longitude = math.radians(record['ra deg'])
    latitude = math.radians(record['dec deg'])
    distance = record['distance kpc'] + offset
    return (distance * math.cos(latitude) * math.cos(longitude),
            distance * math.cos(latitude) * math.sin(longitude),
            distance * math.sin(latitude))


def desktop(browser):
    page = open_atlas(browser)
    capture(page, '01-overview')
    page.mouse.click(733, 242)  # Andromeda label, initial camera
    page.get_by_role('heading', name='Andromeda', exact=True).wait_for()
    page.get_by_text('m_031 · v1', exact=True).wait_for()
    button(page, 'Measure').click()
    query(page, 'M32')
    capture(page, '02-query')
    query(page, 'M 32')
    page.keyboard.press('Enter')
    capture(page, '03-pair')
    if button(page, 'Inspect M 32').count():
        button(page, 'Inspect M 32').click()
        capture(page, '03a-inspect')
        button(page, 'Inspect Andromeda').click()
        capture(page, '03b-return')
    button(page, '2D').click()
    capture(page, '04-projection-dark')
    page.mouse.click(586, 464)  # M 32 reticle in the 2D projection
    capture(page, '05-reticle-click')
    button(page, 'Switch theme').click()
    capture(page, '06-projection-light')
    page.keyboard.press('/')
    for word in ('M31', 'M 31', 'M32', 'M 32'):
        query(page, word)
    page.keyboard.press('Enter')
    capture(page, '07-m32')
    button(page, '3D').click()
    button(page, 'Fit pair').click()
    capture(page, '08-pair-light')
    m32 = source_values(page)
    find(page, 'Andromeda')
    m31 = source_values(page)
    print('Projected X–Y (kpc)', math.dist(
        [m31[k] for k in ('X (kpc)', 'Y (kpc)')],
        [m32[k] for k in ('X (kpc)', 'Y (kpc)')]))
    print('Nominal 3D (kpc)', math.dist(point(m31), point(m32)))
    print('M31 high / M32 low (kpc)', math.dist(
        point(m31, m31['distance plus kpc']),
        point(m32, -m32['distance minus kpc'])))
    page.close()

    page = open_atlas(browser)
    find(page, 'M 32')
    button(page, 'Close up').click()
    capture(page, '09-small')
    find(page, 'Milky Way')
    capture(page, '10-switch')
    button(page, 'Focus').click()
    capture(page, '11-focus')
    button(page, 'Close up').click()
    capture(page, '12-refit')
    page.close()


def mobile(browser, width, height, label):
    page = open_atlas(browser, width, height, touch=True)
    print(width, 'header', page.get_by_role('banner').aria_snapshot())
    capture(page, f'{width}-overview')
    page.touchscreen.tap(*label)
    page.get_by_role('heading', name='Andromeda', exact=True).wait_for()
    page.get_by_text('m_031 · v1', exact=True).wait_for()
    if width < 350:
        page.mouse.move(110, 457)
        page.mouse.wheel(0, 166)
        page.wait_for_timeout(350)
    button(page, 'Measure').tap()
    query(page, '32')
    capture(page, f'{width}-chooser')
    page.keyboard.press('Enter')
    capture(page, f'{width}-pair')
    result = page.get_by_text('6.4842 kpc', exact=True).first
    print(width, 'result box', result.bounding_box(), 'panel box',
          page.get_by_role('complementary').bounding_box())
    result.scroll_into_view_if_needed()
    capture(page, f'{width}-scrolled')
    if button(page, 'Inspect M 32').count():
        button(page, 'Inspect M 32').tap()
        capture(page, f'{width}-inspect')
    page.close()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv('LATTICE_CHROMIUM'))
    print('Chromium', browser.version)
    desktop(browser)
    mobile(browser, 390, 844, (247, 150))
    # On alpha.6 the former target (60,171) is now Leo A.
    mobile(browser, 320, 568, (247, 130))
    browser.close()

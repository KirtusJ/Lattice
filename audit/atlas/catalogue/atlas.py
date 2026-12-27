"""Run in built checkout, passing a fresh output directory. No capture hooks or rendering overrides."""
from pathlib import Path
import math, os, subprocess, json, sys
from playwright.sync_api import sync_playwright, expect
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
asset=Path("docs/example/Local-Group.html").resolve()
subprocess.run(["./lattice","--db","examples/Local-Group.json","atlas","--output",out/asset.name],check=True)
assert (out/asset.name).read_bytes()==asset.read_bytes()
points={x["id"]:x for x in json.loads(subprocess.check_output(["./lattice","--db","examples/Local-Group.json","atlas"]))["points"]}
assert len(points)==106
mw, m31,m32=(points[k]["xyz"] for k in ["mw","m_031","m_032"])
xy=math.dist(m31[:2],m32[:2]); d1=math.dist(mw,m31); d2=math.dist(m31,m32)
print("Separation kpc, MW-M31, M31-M32, M31-M32 xy",d1,d2,xy)
assert xy<1 and round(d1,2)==780.22 and round(d2,4)==6.4842
errors=[]
def capture(name):
    page.mouse.move(2,3)
    page.evaluate("async()=>{await document.fonts.ready; for(let i=0;i<4;i++) await new Promise(requestAnimationFrame)}")
    data=page.screenshot(path=out/(name+'.png'))
    print(name,page.locator("#status").inner_text(),"identical to guide?",data==(Path("docs/screens")/(name+".png")).read_bytes())
def click(name):
    page.get_by_role("button",name=name,exact=True).click()
def measure(label,result):
    click("Measure")
    page.keyboard.type(label)
    page.keyboard.press("Enter")
    expect(page.locator("#distance")).to_have_text(result)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("LATTICE_CHROMIUM"))
    print(browser.version)
    page=browser.new_page(viewport={"width":1480,"height":950},reduced_motion="reduce",offline=True)
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("request",lambda r: errors.append(r.url) if r.url.startswith('http') else None)
    page.set_default_timeout(5000)
    page.goto(asset.as_uri())
    expect(page.locator("#title")).to_have_text("Milky Way")
    capture("atlas")
    click("Vicinity")
    capture("vicinity")
    click("Close up")
    capture("milky-way")
    click("Overview")
    measure("M31","780.22 kpc")
    click("Switch theme")
    capture("ruler")
    click("Switch theme")
    page.locator("#map").focus()
    for key in ["ArrowRight","ArrowDown","=","-"]:
        page.keyboard.press(key)
        expect(page.locator("#distance")).to_have_text("780.22 kpc")
    click("2D")
    expect(page.locator("#distance")).to_have_text("780.22 kpc")
    click("Inspect Andromeda")
    measure("M32","6.4842 kpc")
    click("Fit pair")
    capture("overlap")
    click("Inspect M 32")
    expect(page.locator("#body")).to_contain_text("47 kpc")
    expect(page.locator("#distance")).to_have_text("6.4842 kpc")
    click("Overview")
    print("Overview after 2D, 2D still active =",page.locator("#two").get_attribute("aria-pressed"))
    print("Page or network errors",errors)
    assert not errors
    browser.close()

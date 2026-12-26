"""B4 discriminators. Run by replay.py against a fresh local Glass Bay."""
def observe(page):
    p = page.locator
    vertex = p('[data-node=questions]')
    vertex.locator('.core').click()
    p('#panel h2:has-text("Open questions")').wait_for()
    p('[data-a=edit]').click()
    p('#modal [name=body]').fill('Revised body')
    p('#modal button.primary').click()
    p('#panel .meta:has-text("v2")').wait_for()
    vertex.locator('.core').hover()
    page.mouse.move(4, 4)
    vertex.locator('.core').hover()
    result = {
        'panel': p('#panel .meta .mono').inner_text(),
        'vertex': vertex.get_attribute('aria-label'),
        'tooltip': p('#hint').inner_text().splitlines()[0],
    }
    p('[data-tab="1"]').click()
    p('[data-v="1"]').click()
    p('#panel .meta:has-text("v1")').wait_for()
    result['history'] = p('#panel .meta .mono').inner_text()
    p('[data-a=more]').click()
    p('[data-do=trace]').click()
    result['trace_root'] = p('#modal pre').evaluate('(el)=>JSON.parse(el.textContent)[0]')
    return result


def mobile(page):
    el = page.locator('[data-node=crew]')
    el.focus()
    el.press('Enter')
    page.wait_for_selector('[data-a=close]:focus')
    page.keyboard.press('Escape')
    page.locator('#aside').wait_for(state='hidden')
    page.evaluate('new Promise(resolve=>requestAnimationFrame(()=>resolve(1)))')
    return page.evaluate('document.activeElement.dataset.node || document.activeElement.tagName')


def drag(page):
    # There is exactly one pair on this fixture with reciprocal endpoints.
    def separation():
        return page.evaluate("""() => {
          const lines=Array.from(document.querySelectorAll('.thread .fiber'),el=>{
            const at=f=>el.getPointAtLength(el.getTotalLength()*f)
            return [at(0),at(.5),at(1)]
          })
          const d=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)
          for(const [i,[a,b,c]] of lines.entries())
            for(const [x,y,z] of lines.slice(0,i))
              if(d(a,z)<.2&&d(c,x)<.2)return Math.round(d(b,y)*100)/100
          return null
        }""")
    before = separation()
    node = page.locator('[data-node=n00001] .core')
    r = node.bounding_box()
    x,y = r['x']+r['width']/2, r['y']+r['height']/2
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x+30,y+10,steps=3)
    page.mouse.up()
    return {'before':before, 'after':separation(), 'deltaX':round(node.bounding_box()['x']-r['x'],1)}


def touch(page):
    """A compatibility click should not activate a freshly opened inspector."""
    p = page.locator
    p('[data-node=camera]').press('Enter')
    p('#panel .rel[data-id=gauge]').click()
    p('#panel h2:has-text("Tide gauge")').wait_for()
    p('[data-a=close]').click()
    p('#aside').wait_for(state='hidden')
    page.evaluate("""() => {
      window.taps=[]
      for(const type of ['pointerdown','pointerup','click'])
        document.addEventListener(type,e=>{
          let target=e.target.closest('[data-node]')?.dataset.node ||
                     e.target.closest('button')?.dataset.id ||
                     e.target.closest('button')?.dataset.a || e.target.tagName
          taps.push([type,target])
        },{capture:true,once:true})
    }""")
    p('[data-node=gauge] .core').tap()
    p('#aside').wait_for()
    page.evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(1))))')
    return dict(events=page.evaluate('taps'),selected=p('.vertex.selected').get_attribute('data-node'))

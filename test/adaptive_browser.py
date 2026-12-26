"""Browser regression checks for the position editor and adaptive Field."""
import json
import unittest

from playwright.sync_api import expect
import browser


class Adaptive(browser.Browser):
    def test_saved_xyz(self):
        self.cli('init')
        self.start()
        self.click('header [data-a=create]')
        self.field('id').fill('trial')
        self.field('title').fill('Trial')
        self.click('.positionPanel summary')
        self.field('coord0').fill('-0.8')
        self.submit(error=True)
        self.field('coord1').fill('0')
        self.field('coord2').fill('1')
        self.field('featured').check()
        self.click('#timeBounds')
        self.field('tick0').fill('0')
        self.field('tick1').fill('3')
        self.submit()
        self.panel('Trial',1)
        expect(self.find('[data-node=trial]')).to_have_attribute('data-xyz','-0.8,0,1')
        r=self.cli('show','trial')
        self.assertIn(dict(type='lattice/placement/v1',xyz=[-.8,0,1],featured=True),r['components'])
        self.assertIn(dict(type='lattice/time/v1',start=0,end=3),r['components'])
        before=self.raw('export')
        self.act('settings')
        self.field('meaning0').fill('Phase <one>')
        self.submit()
        expect(self.find('#axisLegend')).to_contain_text('Phase <one>')
        self.p.reload();self.ready()
        self.click('#fullField')
        expect(self.find('#fieldReadout')).to_contain_text('1 / 1')
        expect(self.find('#axisLegend')).to_contain_text('Phase <one>')
        self.click('[data-projection="2d"]')
        expect(self.find('[data-node=trial]')).to_be_visible()
        self.click('[data-projection="3d"]')
        self.click('#fullField')
        self.act('settings')
        self.field('placements').uncheck()
        self.submit()
        expect(self.find('#axisLegend')).to_contain_text('Automatic')
        self.assertEqual(self.raw('export'),before)
        self.act('settings')
        self.field('placements').check()
        self.submit()
        self.act('edit')
        self.menu('clearPoint')
        self.field('featured').uncheck()
        self.submit()
        self.panel('Trial',2)
        self.assertEqual(self.cli('show','trial')['components'],[dict(type='lattice/time/v1',start=0,end=3)])
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.click('[data-axis=step]')
        self.find('#frame').evaluate("s=>{s.value=1;s.dispatchEvent(new Event('input'))}")
        expect(self.find('[data-node=trial]')).to_have_attribute('data-xyz','-0.8,0,1')

    def test_group_quiet_and_reversible(self):
        self.cli('init','--sample','archipelago')
        self.start()
        before=self.raw('export')
        info=self.find('#fieldReadout')
        expect(info).to_contain_text('groups')
        def count(name):
            return int(info.get_attribute('data-'+name))
        self.assertLess(count('drawn'),2068)
        self.assertEqual(count('culled'),0)
        self.act('settings')
        self.field('detail').select_option('off')
        self.submit()
        expect(info).to_have_attribute('data-groups','0')
        self.assertEqual(count('resident'),2068)
        self.act('settings')
        self.field('detail').select_option('auto')
        self.submit()
        expect(info).to_contain_text('groups')
        self.click('#locate')
        expect(info).not_to_contain_text('2068 / 2068')
        self.assertGreater(count('culled'),0)
        self.click('#scale')
        expect(info).to_contain_text('2068 / 2068')
        self.assertEqual(self.raw('export'),before)

    def test_coincident_groups(self):
        self.cli('init')
        # Ninety-nine overlapping records and a remote landmark. The default
        # selection must not be the center of the coincident group.
        changes=[dict(op='create',id='a',title='First',components=[dict(type='lattice/placement/v1',xyz=[1,1,1],featured=True)])]
        for i in range(99):
            changes.append(dict(op='create',id='n'+str(i),title='Center '+str(i),
                                components=[dict(type='lattice/placement/v1',xyz=[0,0,0],featured=False)]))
        self.cli('apply','-',data=json.dumps(dict(expected=0,changes=changes)).encode())
        self.start()
        self.act('settings')
        self.field('detail').select_option('always')
        self.submit()
        self.click('#fullField')
        info=self.find('#fieldReadout')
        expect(info).to_have_attribute('data-groups','1')
        expect(info).to_have_attribute('data-resident','1')
        x,y=self.find('#world').evaluate("e=>{const m=e.getScreenCTM();return [m.e,m.f]}")
        self.p.mouse.move(x,y)
        expect(self.find('#hint')).to_contain_text('99 records')
        self.p.keyboard.down('Shift')
        self.p.mouse.click(x,y)
        self.p.keyboard.up('Shift')
        expect(self.find('#nearCount')).to_contain_text('99 in group')
        self.find('#nearQuery').fill('First')
        expect(self.find('#nearRows button')).to_have_count(0)
        self.click('#closeNearby')
        self.p.mouse.click(x,y)
        expect(self.find('#scale')).to_have_text('240%')
        self.panel('First',1)
        self.click('#scale')
        expect(info).to_contain_text('100 / 100')
        expect(info).to_contain_text('Grouped links')
        self.click('#orientation')
        self.click('#browseField')
        expect(self.find('#nearCount')).to_contain_text('1–30 of 100')
        self.click('#nearNext')
        expect(self.find('#nearCount')).to_contain_text('31–60 of 100')
        self.find('#nearQuery').fill('Center 96')
        self.click('#nearRows .option')
        self.panel('Center 96',1)
        expect(info).to_have_attribute('data-groups','1')
        expect(info).to_have_attribute('data-resident','2')
        self.find('#canvas').press('g')
        self.find('#nearQuery').fill('No such point')
        expect(self.find('#nearCount')).to_contain_text('No matches')
        self.click('#closeNearby')
        self.click('#locate')
        self.click('#exploreTime')
        expect(self.find('#reelBody')).to_have_attribute('aria-busy','false')
        self.find('#canvas').press('g')
        # A native dialog close event can fire after a synchronous reopen.
        state=self.p.evaluate("""async()=>{
          closeNearby.click()
          canvas.dispatchEvent(new KeyboardEvent('keydown',{key:'g',bubbles:true}))
          nearQuery.value='Center 42'
          nearQuery.dispatchEvent(new Event('input'))
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
          return [nearby.open,nearQuery.value,nearRows.children.length,typeof nearQuery.oninput]
        }""")
        self.assertEqual(state,[True,'Center 42',1,'function'])
        self.click('#nearRows .option')
        expect(self.find('#reelList')).to_have_value('n42')


    def test_excerpts_arrive_and_unload(self):
        self.cli('init','--sample','archipelago')
        self.start()
        before=self.raw('export')
        info=self.find('#fieldReadout')
        calls=[]
        self.p.on('request',lambda r: calls.append(r.post_data_json) if r.url.endswith('/api') and r.post_data_json.get('action')=='captions' else None)
        expect(info).to_have_attribute('data-excerpts','0')
        self.click('#locate')
        expect(info).not_to_have_attribute('data-excerpts','0')
        self.assertEqual(len(calls),1)
        req=calls[0]
        keys=req['keys']
        self.assertIn(['moonwake',1],keys)
        self.assertEqual(len(keys),int(info.get_attribute('data-excerpts')))
        self.assertLessEqual(len(keys),8)
        self.assertEqual(len(req['snapshot']),64)
        self.assertEqual(req['expected'],json.loads(before)['generation'])
        self.click('#scale')
        expect(info).to_have_attribute('data-excerpts','0')
        self.click('#locate')
        expect(info).not_to_have_attribute('data-excerpts','0')
        self.assertEqual(len(calls),2)
        self.go('records')
        expect(info).to_have_attribute('data-excerpts','0')
        self.go('mesh')
        self.act('settings')
        self.field('excerpts').uncheck()
        self.submit()
        self.click('#locate')
        self.p.wait_for_timeout(350)
        expect(info).to_have_attribute('data-excerpts','0')
        self.assertEqual(self.raw('export'),before)

    def test_stale_excerpts(self):
        self.cli('init','--sample','archipelago')
        self.start()
        info=self.find('#fieldReadout')
        # Delay the real response even if its fetch has already completed.
        self.p.evaluate("""()=>{
          const real=window.fetch
          window.fetch=async(...args)=>{
            const r=await real(...args)
            if(JSON.parse(args[1].body).action==='captions'){
              const rows=await r.json()
              return {ok:true,json:()=>new Promise(res=>{document.body.dataset.held="yes";window.release=()=>res(rows)})}
            }
            return r
          }
        }""")
        self.click('#locate')
        expect(self.find('body')).to_have_attribute('data-held','yes')
        self.click('#scale')
        self.p.evaluate('window.release()')
        self.p.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        expect(info).to_have_attribute('data-excerpts','0')
        expect(info).to_contain_text('2068 / 2068')

    def test_editor_from_list_after_projection_change(self):
        self.cli('init','--sample','glass-bay')
        self.start()
        self.go('records')
        for mode in ['2d','3d']:
            self.act('settings')
            self.field('projection').select_option(mode)
            self.submit()
            self.act('edit')
            expect(self.find('#modal')).to_be_visible()
            expect(self.find('[data-do=usePoint]')).to_have_count(0)
            self.dismiss()

    def test_axes_never_from_name(self):
        self.cli('init','Strata')
        self.start()
        self.act('settings')
        expect(self.field('meaning0')).to_have_value('')

    def test_keep_flat_drag(self):
        self.cli('init')
        placement=dict(type='lattice/placement/v1',xyz=[0,0,-.4],featured=True)
        self.cli('apply','-',data=json.dumps(dict(expected=0,changes=[dict(op='create',id='a',title='First',components=[placement])])).encode())
        self.start()
        self.click('[data-projection="2d"]')
        dot=self.find('[data-node=a]:not([data-xyz]) .core')
        expect(dot).to_be_visible()
        # The original unit mapping stays on the canvas after resize.
        self.p.set_viewport_size(dict(width=1230,height=800))
        self.p.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        box=dot.bounding_box()
        x,y=box['x']+box['width']/2,box['y']+box['height']/2
        self.p.mouse.move(x,y)
        self.p.mouse.down()
        self.p.mouse.move(x-20,y-10,steps=3)
        self.p.mouse.up()
        self.act('edit')
        self.menu('clearPoint')
        expect(self.find('.positionPanel summary')).to_contain_text('featured')
        self.menu('usePoint')
        self.submit()
        self.panel('First',2)
        point=self.cli('show','a')['components'][0]
        self.assertLess(point['xyz'][0],0)
        self.assertLess(point['xyz'][1],0)
        self.assertEqual(point['xyz'][2],-.4)
        self.assertTrue(point['featured'])


def load_tests(loader,tests,pattern):
    return unittest.TestSuite(Adaptive(n) for n in Adaptive.__dict__ if n.startswith('test_'))

if __name__=='__main__':
    unittest.main()

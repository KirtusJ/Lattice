"""Coordinates are authored data. They may not rewrite citations or other components."""
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from core.document import Fault, encoded, blank
from core.placement import PLACE_TAG, placement, valid
from core.storage import Store
from core.temporal import TIME_TAG
from core.web import Workspace

POINT = dict(xyz=[-1, .25, 1], featured=True)
CUSTOM = {"type":"other", "untouched":[-0.0, 12345678912345, "old\r\nnew"]}


class Placement(unittest.TestCase):
    def test_malformed(self):
        for xyz in [[], [0], [0,0], [0,0,0,0], [True,0,1], [None,0,0], ["1",0,0],
                    [1.01,-1,0], [-1.2,0,0], [float("nan"),0,0], [float("inf"),0,0]]:
            self.assertFalse(valid(dict(xyz=xyz,featured=True)))
        self.assertFalse(valid(dict(POINT,featured=1)))
        self.assertFalse(valid(dict(POINT,unknown=None)))
        self.assertFalse(valid(dict(xyz=None,featured=False)))
        self.assertTrue(valid(dict(xyz=None,featured=True)))
        good=dict(type=PLACE_TAG,**POINT)
        for items in ([good,good],[dict(good,future=1)],[dict(type=PLACE_TAG)]):
            self.assertEqual(placement(dict(components=items)),(None,True))

    def test_revisions_and_locks(self):
        for ext in ('json','sqlite'):
            with self.subTest(ext=ext),TemporaryDirectory() as d:
                store=Store(Path(d)/('map.'+ext))
                store.init(blank("Placement"))
                w=Workspace(store)
                def save(pos, items, create=False, w=w):
                    state=w.handle(dict(action='state'))
                    changes=[dict(op='create',title='Study',id='study')] if create else [dict(op='revise',id='study')]
                    return w.handle(dict(action='apply',expected=state['generation'],snapshot=state['snapshot'],
                                         changes=changes,jsonFields=dict(components=encoded(items).decode()),
                                         worldSpan=[0,7],placement=pos))
                save(POINT,[CUSTOM],True)
                w.handle(dict(action='apply',expected=1,changes=[dict(op='lock',name='First')]))
                items=store.read()['revisions'][0]['components']
                self.assertEqual(items,[CUSTOM,dict(type=PLACE_TAG,**POINT),dict(type=TIME_TAG,start=0,end=7)])
                before=encoded(store.read())
                for bad in [dict(POINT,xyz=[0,False,0]),dict(POINT,featured=1),{},[]]:
                    with self.assertRaises(Fault):save(bad,items)
                    self.assertEqual(before,encoded(store.read()))
                save(None,items)
                now=w.handle(dict(action='state',compact=True))
                self.assertEqual(now['placements'],{'study@1':POINT})
                self.assertEqual(w.handle(dict(action='editor',id='study',lock='First'))['_placement'],(POINT,False))
                self.assertEqual(w.handle(dict(action='editor',id='study'))['_placement'],(None,False))
                self.assertEqual(encoded(store.read()['revisions'][-1]['components']),
                                 encoded([CUSTOM,dict(type=TIME_TAG,start=0,end=7)]))

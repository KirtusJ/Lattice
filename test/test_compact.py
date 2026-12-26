"""A display packet has no authority over record, packet or protocol semantics."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.document import encoded
from core.sample import sample
from core.storage import Store
from core.web import Workspace

class Compact(unittest.TestCase):
    def test_live_and_baseline_render_inputs(self):
        for name in ('glass-bay','nine-knocks','archipelago'):
            doc=sample(name)
            with TemporaryDirectory() as d:
                store=Store(Path(d)/'input.json')
                store.init(doc)
                w=Workspace(store)
                original=encoded(w.current())
                for lock in [None]+[b['name'] for b in doc['locks']]:
                    req=dict(action='state',lock=lock)
                    full=w.handle(req)
                    small=w.handle(dict(req,compact=True))
                    self.assertNotIn('edges',small)
                    self.assertEqual(full['nodes'],small['nodes'])
                    self.assertEqual(full['snapshot'],small['snapshot'])
                    ids=[n['id'] for n in small['nodes']]
                    actual=[(ids[i],ids[j],status) for i,j,status in small['displayEdges']]
                    self.assertEqual(actual,[(e['source'],e['to'],e['drift'] | (4 if e['noCanon'] else 0))
                                            for e in full['edges']])
                    self.assertEqual(full,w.handle(req))
                    self.assertEqual(original,encoded(w.current()))
                    if name=='archipelago':
                        self.assertLess(len(encoded(small['displayEdges'])),len(encoded(full['edges']))//5)

if __name__=='__main__':
    unittest.main()

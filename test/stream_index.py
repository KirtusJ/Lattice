"""Differential controls. Run python3 -B -m unittest test.stream_index."""
import itertools
from pathlib import Path
import tempfile
import unittest

from core.document import blank, encoded, Fault, validate
from core.storage import Store
from core.temporal import slice_graph, TIME_TAG, TICK_MAX
from core.web import Workspace
from core.workspace import apply, View


def fixture():
    return apply(blank("Order"),[
        dict(op="create", id="z", title="First", links=[dict(to="z")]),
        dict(op="create", id="y", title="Second", role="Catalyst",
             links=[dict(to="z", type="sees", propagate=True), dict(to="z", type="uses")]),
        dict(op="create", id="x", title="Third", links=[dict(to="y")]),
        dict(op="lock", name="Prior"),
        dict(op="revise", id="z", title="Loop", links=[dict(to="x"),dict(to="z")]),
        dict(op="revise", id="x", title="Alternate", links=[]),
        dict(op="select", id="x", version=1),
        dict(op="canon", id="y", chosen=False),
    ],0)[0]


class IndexedWorld(unittest.TestCase):
    def test_indexed_guard(self):
        with tempfile.TemporaryDirectory() as td:
            for kind in (".json",".sqlite"):
                store=Store(Path(td)/("world"+kind))
                doc=fixture()
                store.init(doc)
                service=Workspace(store)
                snapshot=service.handle(dict(action="generation",withSnapshot=True))["snapshot"]
                pending=dict(action="query",request=dict(query="slice",tick=0),compact=True,
                             expected=doc["generation"],snapshot=snapshot,indexed=True)
                direct=service.handle(dict(action="query",request=pending["request"]))
                self.assertEqual(direct,slice_graph(doc,tick=0))
                self.assertIn("pinRows",service.handle({**pending,"indexed":False}))
                result=service.handle(pending)
                self.assertEqual(result.get("snapshot"),snapshot)
                self.assertIn("activeRows",result)
                self.assertNotIn("pinRows",result)
                for patch in [
                        {"expected":True},{"expected":None},{"snapshot":None},{"snapshot":"0"*64},
                        {"compact":1},{"indexed":1},{"lock":"Prior"},
                        {"request":{"query":"slice","tick":None}},
                        {"request":{"query":"slice","tick":True}},
                        {"request":{"query":"slice","tick":1.0}},
                        {"request":{"query":"slice","tick":TICK_MAX+1}},
                        {"request":{"query":"slice","tick":-TICK_MAX-1}},
                        {"request":{"query":"slice","tick":0,"lock":"Prior"}},
                        {"request":{"query":"slice","step":0}},
                        {"request":{"query":"slice","tick":0,"extra":0}},
                        {"request":{"query":"summary"}},{"request":[]}
                ]:
                    with self.subTest(kind=kind,patch=patch),self.assertRaises(Fault):
                        service.handle({**pending,**patch})
                for key in ("snapshot","expected"):
                    with self.assertRaises(Fault):
                        service.handle({k:v for k,v in pending.items() if k!=key})
                # A caller cannot poison a later reply by mutating an earlier one.
                result["activeRows"].clear()
                self.assertEqual(len(service.handle(pending)["activeRows"]),3)
                store.commit([dict(op="revise",id="x",title="New")],doc["generation"])
                with self.assertRaises(Fault):
                    service.handle(pending)

    def test_every_span_assignment(self):
        from core.temporal import indexed_world
        doc=fixture()
        choices=[None,(-1,0),(0,0),(1,1),(-1,1),(1,0)]
        count=0
        for assignment in itertools.product(choices,repeat=3):
            for key,bounds in zip("xyz",assignment,strict=True):
                for r in doc["revisions"]:
                    if r["id"]==key and r["version"]==doc["heads"][key]:
                        r["components"]=[] if bounds is None else [
                            dict(type=TIME_TAG,start=bounds[0],end=bounds[1])]
            before=encoded(validate(doc))
            view=View(doc)
            live=slice_graph(doc)
            for tick in (-TICK_MAX,-2,-1,0,1,2,TICK_MAX):
                msg=indexed_world(view,tick)
                here=set()
                nodes=[]
                for i,incoming,outgoing,outside,risk in msg["activeRows"]:
                    n=live["nodes"][i]
                    nodes.append({**n,"incoming":incoming,"outgoing":outgoing,
                                  "outside":outside,"risk":risk})
                    here.add(n["id"])
                edges=[e for e in live["edges"] if e["source"] in here and e["to"] in here]
                decoded={**live,"mode":"tick","tick":msg["tick"],"nodes":nodes,
                         "edges":edges,"omitted":sum(n["outside"] for n in nodes)}
                self.assertEqual(msg["generation"],doc["generation"])
                self.assertEqual(decoded,slice_graph(doc,tick=tick),(assignment,tick))
                count+=1
            self.assertEqual(encoded(doc),before)
        self.assertEqual(count,1512)

    def test_empty_and_nonlive(self):
        from core.temporal import indexed_world
        self.assertEqual(indexed_world(View(blank("Empty")),0)["activeRows"],[])
        with self.assertRaises(Fault):
            indexed_world(View(fixture(),"Prior"),0)


if __name__=="__main__":
    unittest.main()

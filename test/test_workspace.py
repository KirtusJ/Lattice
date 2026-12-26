import unittest
from core.workspace import apply, View, compare
from core.document import blank, Fault, loads, encoded, validate
from copy import deepcopy


def new(k, *to):
    return dict(op="create", id=k, title=k, role="Catalyst", links=[{"to": i} for i in to])


def run(doc, *ops):
    return apply(doc, list(ops), doc["generation"])[0]


class Tests(unittest.TestCase):
    def test_self(self):
        d = run(blank("Self"), new("a", "a"))
        repair = dict(op="repair", id="a")
        with self.assertRaises(Fault):
            run(d, repair)
        d = run(d, dict(op="revise", id="a", body="edited"))
        self.assertEqual(View(d).links[0]["drift"], 2)
        d = run(d, repair)
        self.assertEqual(View(d).links[0]["drift"], 0)
        self.assertEqual(View(d).get("a", 2)["links"][0]["version"], 1)
        with self.assertRaises(Fault):
            run(d, repair)

    def test_cycle(self):
        d = run(blank("Pair"), new("a"), new("b", "a"),
                dict(op="revise", id="a", links=[dict(to="b")]), new("tail", "b"))
        self.assertEqual([n["cycle"] for n in View(d).graph()["nodes"]], [True, True, False])
        old = encoded(d)
        d2 = run(d, dict(op="reconcile", ids=["a", "b"]))
        self.assertEqual([n["risk"] for n in View(d2).graph()["nodes"]], [0, 0, 1])
        self.assertEqual(encoded(d), old)
        self.assertEqual(len(View(d2).trace("a")), 2)
        with self.assertRaises(Fault):
            run(d2, dict(op="reconcile", ids=["a", "b"]))

    def test_branch(self):
        d = run(blank("Field"), new("a"), new("b", "a"), dict(op="lock", name="pilot"))
        d = run(d, dict(op="revise", id="a", title="2"), dict(op="repair", id="b"))
        d = run(d, dict(op="revise", id="a", title="3", base=1))
        self.assertEqual(View(d).get("a")["parent"], 1)
        self.assertEqual(View(d).get("b")["role"], "Catalyst")
        self.assertEqual(View(d, "pilot").links[0]["drift"], 0)
        self.assertEqual(len(compare(d, "pilot")), 2)
        d = run(d, dict(op="select", id="a", version=1))
        self.assertEqual(View(d).links[0]["drift"], 2)
        self.assertEqual(View(d).trace("b")[1]["version"], 2)
        self.assertEqual(View(d).get("a", 3)["title"], "3")

    def test_unsettled(self):
        d = run(blank("Field"), new("a"), new("b", "a"), dict(op="canon", id="a", chosen=False))
        self.assertTrue(View(d).links[0]["noCanon"])
        self.assertEqual(View(d).graph()["nodes"][1]["risk"], 1)
        with self.assertRaises(Fault):
            run(d, dict(op="repair", id="b"))
        d = run(d, dict(op="canon", id="a", chosen=True))
        self.assertEqual(View(d).graph()["nodes"][1]["risk"], 0)

    def test_protocol(self):
        d = run(blank("P"), dict(new("p"), kind="Protocol", rules={"use":["cite"],"avoid":["infer"]}),
                new("b","p"), new("c","b"), dict(new("d"), links=[dict(to="b", propagate=True)]))
        d = run(d, dict(op="revise", id="p", rules={"use":["new"],"avoid":[]}))
        self.assertFalse(View(d).trace("c", guidance=True))
        self.assertEqual(View(d).trace("d", guidance=True)[0]["rules"]["use"], ["cite"])
        self.assertEqual(View(d).trace("b", guidance=True)[0]["depth"], 1)

    def test_bad_data(self):
        for text in ('{"a":1,"a":2}', 'NaN', '1e-9000', '1e900', '"\\ud801"', '9007199254740992'):
            with self.subTest(text=text), self.assertRaises(Fault):
                loads(text)
        d = run(blank("Fail"), new("a"), new("b","a"))
        for v in (False, True, 1.0, {}, 2, None):
            x = deepcopy(d)
            x["revisions"][1]["links"][0]["version"] = v
            with self.subTest(v=v), self.assertRaises(Fault):
                validate(x)
        with self.assertRaises(Fault):
            run(d, new("c"), new("b"))
        self.assertNotIn("c", d["heads"])

    def test_future_lock(self):
        source = dict(new("s"), links=[{"to":"d","version":2}])
        with self.assertRaisesRegex(Fault, "does not yet exist"):
            run(blank("Batch"), new("d"), source, dict(op="lock",name="draft"),
                dict(op="revise",id="d",title="too late"))
        with self.assertRaisesRegex(Fault, "does not yet exist"):
            run(blank("Batch"), dict(new("s"), links=[{"to":"s","version":2}]), dict(op="repair",id="s"))

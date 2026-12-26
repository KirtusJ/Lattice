"""Apply a browser snapshot condition inside the writer's critical section."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from core.document import Fault, blank, digest, encoded
from core.storage import Store
from core.web import Workspace


class WriterSnapshot(TestCase):
    def test_replacement_before_write_lock(self):
        for driver in ("sqlite", "json"):
            with self.subTest(driver=driver), TemporaryDirectory() as root:
                store = Store(Path(root) / ("live." + driver))
                other = Store(Path(root) / ("other." + driver))
                store.init(blank("Initial"))
                other.init(blank("Replacement"))
                view = Workspace(store)
                observed = view.handle({"action": "state"})["snapshot"]
                before = encoded(other.read())
                commit = store.commit

                def replace_then_write(*args, other=other, store=store, commit=commit, **kwargs):
                    # Even a correct web-layer preflight would be stale by now.
                    other.path.replace(store.path)
                    return commit(*args, **kwargs)

                update = dict(action="apply", expected=0, snapshot=observed,
                              changes=[dict(op="rename", name="Draft")])
                with patch.object(store, "commit", side_effect=replace_then_write) as writer:
                    with self.assertRaises(Fault) as error:
                        view.handle(update)
                    self.assertEqual(writer.call_count, 1)
                self.assertEqual(error.exception.code, "conflict")
                self.assertEqual(encoded(store.read()), before)
                current = view.handle({"action": "state"})["snapshot"]
                self.assertNotEqual(current, observed)
                self.assertEqual(current, digest(store.read()))
                receipt = view.handle(dict(update, snapshot=current))
                self.assertEqual(receipt["generation"], 1)
                self.assertEqual(store.read()["name"], "Draft")

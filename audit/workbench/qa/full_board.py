"""Browser at the revision ceiling. Run from a built repository root."""
import json
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0, str(Path.cwd() / 'test'))
from board_browser import Board, expect  # noqa: E402


class Scale(Board):
    def test_ceiling(self):
        expect.set_options(timeout=30000)
        self.db = self.folder / 'cards.json'
        self.cli('init')
        change = dict(op='create', kind='Work item', id='a', title='Inventory',
                      facts={'status': 'To do', 'owner': 'River'})
        self.cli('apply', '-', data=json.dumps(dict(expected=0, changes=[change])).encode())
        doc = json.loads(self.db.read_bytes())
        row = doc['revisions'][0]
        doc['revisions'] = [dict(row, id=f'task-{n:05d}') for n in range(24999)]
        doc['heads'] = {record['id']: 1 for record in doc['revisions']}
        self.db.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        self.cli('verify')
        start = time.monotonic()
        self.start()
        self.p.set_default_timeout(30000)
        expect(self.find('[data-card]')).to_have_count(20)
        opened = time.monotonic()
        key = 'task-24998'
        self.find('#findWork').fill(key)
        self.card(key, 0)
        expect(self.find('[data-card]')).to_have_count(1)
        found = time.monotonic()
        self.move(key, 'Done')
        self.card(key, 3)
        end = time.monotonic()
        print('24999 cards, launch, filter, move wall seconds',
              *(round(t, 3) for t in (opened-start, found-opened, end-found)), flush=True)
        saved = self.db.read_bytes()
        data = json.loads(saved)
        self.assertEqual(len(data['revisions']), 25000)
        self.assertEqual(data['heads'][key], 2)
        self.assertEqual(data['revisions'][-1]['facts'], dict(status='Done', owner='River'))
        self.assertEqual(data['revisions'][:-1], doc['revisions'])
        self.card(key).locator('[data-move]').click()
        self.field('status').select_option('In review')
        self.find('#modal .primary').click()
        expect(self.find('#modal')).to_contain_text('25,000')
        self.assertEqual(saved, self.db.read_bytes())
        self.cli('verify')


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([Scale('test_ceiling')]))
    sys.exit(not result.wasSuccessful())

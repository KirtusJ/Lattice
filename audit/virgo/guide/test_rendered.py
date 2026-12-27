"""Small public-guide fixtures. Run with python3 -B audit/virgo/guide/test_rendered.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import rendered


SKY = "The Milky Way and Andromeda in a three-dimensional selection from the Local Group."
ATLAS = "docs/screens/atlas.png"
COAST = "docs/screens/regions-coast.webp"
FIRST = f"![{SKY}]({ATLAS})"
SECOND = f"![Four records]({COAST})"
HIDDEN = f"<!-- {FIRST} -->"
WRONG = f"![{SKY}][atlas-demo]\n\n[atlas-demo]: {COAST}"
EXPECTED = [
    dict(page="README.md", path=ATLAS, alt=SKY),
    dict(page="README.md", path=COAST, alt="Four records"),
    dict(page="docs/other.md", path=COAST, alt="Coast in 3D"),
]


class Guide(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        (self.root / "docs/screens").mkdir(parents=True)
        for path in (ATLAS, COAST):
            (self.root / path).touch()
        (self.root / "docs/other.md").write_text("![Coast in 3D](screens/regions-coast.webp)")

    def check(self, first=FIRST, second=SECOND, banner=rendered.BANNER):
        (self.root / "README.md").write_text(f"{banner}\n\n{first}\n\n{second}\n")
        return rendered.require(self.root, EXPECTED)

    def test_issue_1(self):
        self.assertEqual(self.check(), EXPECTED)
        for change in (HIDDEN + "\n\n" + WRONG, FIRST + "\n\n" + WRONG,
                       HIDDEN, FIRST.replace(ATLAS, COAST)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Screenshot"):
                self.check(change)

    def test_equivalent_renderings(self):
        for equivalent in (
                FIRST, f"![{SKY}][demo]\n\n[Demo]: ./{ATLAS}",
                f"![{SKY}][]\n\n[{SKY}]: {ATLAS}",
                f"![{SKY}]\n\n[{SKY}]: {ATLAS}",
                FIRST.replace("Milky Way", "*Milky* W&#97;y"),
                FIRST.replace("atlas.png", "%61tlas.png"),
                f"{HIDDEN}\n\n{FIRST}", f"`{FIRST}`\n\n{FIRST}",
                f"~~~md\n{WRONG}\n~~~\n\n{FIRST}"):
            with self.subTest(equivalent=equivalent):
                self.assertEqual(self.check(equivalent), EXPECTED)

    def test_count_order_alt_and_page(self):
        for first, second in ((FIRST, ""), (FIRST, FIRST+"\n\n"+SECOND),
                              (SECOND, FIRST), (FIRST.replace("Milky Way", "M 32"), SECOND),
                              (f"`{FIRST}`", SECOND), (f"~~~\n{FIRST}\n~~~", SECOND),
                              (f"![{SKY}][undefined]", SECOND)):
            with self.subTest(first=first, second=second), self.assertRaisesRegex(ValueError, "Screenshot"):
                self.check(first, second)
        (self.root / "docs/other.md").write_text("")
        with self.assertRaisesRegex(ValueError, "Screenshot 3"):
            self.check(FIRST, SECOND + f"\n\n![Coast in 3D]({COAST})")

    def test_unsupported_images(self):
        for dest in ("https://example.org/atlas.png", "//example.org/atlas.png",
                     "/" + ATLAS, "../" + ATLAS, "brand/day.png", "data:image/png,1",
                     ATLAS+"#section", ATLAS+"?other", ATLAS+"/", "docs%2fscreens/atlas.png"):
            with self.subTest(dest=dest), self.assertRaisesRegex(ValueError, "image"):
                self.check(f"![{SKY}][demo]\n\n[demo]: {dest}")
        with self.assertRaisesRegex(ValueError, "description"):
            self.check(f"![]({ATLAS})")

    def test_media(self):
        for suffix in ("pdf", "mp4", "mp3"):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, "image"):
                self.check(f"![Extra](https://example.org/view.{suffix})")

    def test_raw_html(self):
        for risk in (f'<img src="{ATLAS}" alt="{SKY}" hidden>',
                     f'<img src="{ATLAS}" alt="{SKY}" srcset="{COAST}">',
                     f"<details>\n\n{FIRST}\n\n</details>",
                     f'<div style="display:none">\n\n{FIRST}\n\n</div>',
                     f'<style>img {{display:none}}</style>\n\n{FIRST}',
                     f'<!--> <img src="{COAST}"> -->\n\n{FIRST}'):
            with self.subTest(risk=risk), self.assertRaisesRegex(ValueError, "unsupported raw markup"):
                self.check(risk)
        with self.assertRaisesRegex(ValueError, "theme banner"):
            self.check(banner=rendered.BANNER.replace("brand/day.png", ATLAS))

    def test_file_set(self):
        extra = self.root / "docs/screens/orphan.png"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "docs/screens differ"):
            self.check()
        extra.unlink()
        (self.root / ATLAS).unlink()
        with self.assertRaisesRegex(ValueError, "docs/screens differ"):
            self.check()


if __name__ == "__main__":
    unittest.main(verbosity=2)

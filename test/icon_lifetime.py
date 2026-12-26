"""The application shell owns a fixed, shared set of symbols."""
import unittest

from playwright.sync_api import expect
import browser


class Icons(browser.Browser):
    def test_repeated_panels(self):
        self.cli("init", "--sample", "glass-bay")
        self.start()
        later = []
        self.p.on("response", lambda r: later.append(r.status) if "/icons.svg" in r.url else None)
        for i in range(24):
            selector = f'[data-tab="{(i+1)%3}"]'
            self.click(selector)
            expect(self.find(selector)).to_have_attribute("aria-pressed", "true")
        self.p.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))")
        print("Icon responses after boot", len(later))
        self.assertEqual(len(later), 0)
        self.assertEqual(self.p.evaluate("""()=>Array.from(document.querySelectorAll("use"))
            .filter(u=>!document.getElementById(u.getAttribute('href').slice(1))).length"""), 0)
        self.assertGreater(self.find('nav button use').first.evaluate("u=>u.getBBox().width"), 1)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Icons("test_repeated_panels")])


if __name__ == "__main__":
    unittest.main()

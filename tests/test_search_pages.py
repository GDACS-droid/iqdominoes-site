"""Offline browser checks for the English and Spanish search pages (Playwright + Chrome)."""
import shutil
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

try:
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.iqdominoes.com"
GUIDE = "/es/how-to-play/"
COUNTER = "/es/pip-counter/"
FILES = {
    "/es/", GUIDE, COUNTER, "/how-to-play/", "/pip-counter/", "/favicon.svg",
    "/assets/domino-tools.css", "/assets/pip-counter.js",
}


@unittest.skipUnless(sync_playwright, "requires Playwright")
class SearchPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        driver = sync_playwright().start()
        cls.addClassCleanup(driver.stop)
        cls.browser = driver.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
            args=["--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"],
        )
        cls.addClassCleanup(cls.browser.close)

    def page(self, width=1280, js=True):
        context = self.browser.new_context(
            viewport={"width": width, "height": 800}, has_touch=True,
            java_script_enabled=js, offline=True, service_workers="block",
        )
        self.addCleanup(context.close)
        unexpected = []

        def serve(route):
            url = urlsplit(route.request.url)
            if f"{url.scheme}://{url.netloc}" != ORIGIN or url.path not in FILES:
                unexpected.append("Unexpected resource request")
                route.abort()
                return
            path = ROOT / url.path.lstrip("/")
            route.fulfill(path=path / "index.html" if url.path.endswith("/") else path)

        context.route("**/*", serve)
        page = context.new_page()
        page.on("pageerror", lambda _: unexpected.append("Browser script error"))
        self.addCleanup(self.assertEqual, unexpected, [])
        return page

    def test_search_alternates(self):
        page = self.page()
        sitemap = ET.parse(ROOT / "sitemap.xml")
        listings = {url.findtext("{*}loc"): url for url in sitemap.findall("{*}url")}
        for route in ("how-to-play/", "pip-counter/"):
            en, es = ORIGIN + "/" + route, ORIGIN + "/es/" + route
            expected = {"en": en, "es": es, "x-default": en}
            for lang, url in (("en", en), ("es", es)):
                page.goto(url)
                self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                self.assertEqual(page.locator('link[rel=canonical]').get_attribute("href"), url)
                self.assertEqual({link.get_attribute("hreflang"): link.get_attribute("href")
                                  for link in page.locator("link[hreflang]").all()}, expected)
                self.assertEqual({link.get("hreflang"): link.get("href")
                                  for link in listings[url].findall("{*}link")}, expected)

    def test_spanish_table_journey(self):
        page = self.page(320)
        page.goto(ORIGIN + "/es/")
        page.get_by_role("link", name="Cómo jugar", exact=True).tap()
        page.wait_for_url(ORIGIN + GUIDE)
        summary = page.locator("summary")
        summary.focus()
        page.keyboard.press("Enter")
        self.assertTrue(page.get_by_text("4 + 5 = 9 puntos", exact=True).is_visible())
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 800})
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.set_viewport_size({"width": 320, "height": 640})
        page.get_by_role("link", name="Contar los puntos de mis fichas").tap()
        page.wait_for_url(ORIGIN + COUNTER)
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 800})
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            self.assertTrue(page.locator(".grid button").evaluate_all(
                "nodes => nodes.every(n => n.offsetWidth >= 44 && n.offsetHeight >= 44)"))
        page.set_viewport_size({"width": 320, "height": 640})
        tile = page.get_by_role("button", name="Ficha 0 y 1", exact=True)
        tile.tap()
        self.assertEqual(page.locator("output").inner_text(), "1 punto · 1 ficha")
        page.locator("#ends button").nth(1).tap()
        self.assertEqual(tile.get_attribute("aria-pressed"), "true")
        tile.press("Space")
        self.assertTrue(page.locator("#clear").is_disabled())
        for end, other in ((0, 5), (3, 4), (7, 7)):
            page.locator("#ends button").nth(end).tap()
            page.locator("#tiles button").nth(other).tap()
        self.assertEqual(page.locator("output").inner_text(), "26 puntos · 3 fichas")
        page.locator("#clear").press("Enter")
        self.assertEqual(page.locator("output").inner_text(), "0 puntos · 0 fichas")
        self.assertTrue(page.locator("#ends button").first.evaluate("el => el === document.activeElement"))
        page.get_by_role("link", name="English").tap()
        page.get_by_role("button", name="Tile 0 and 0", exact=True).press("Enter")
        self.assertEqual(page.locator("output").inner_text(), "0 pips · 1 tile")

    def test_large_text_counter(self):
        for route in (COUNTER, "/pip-counter/"):
            with self.subTest(route=route):
                page = self.page(width=320)
                page.goto(ORIGIN + route)
                page.add_style_tag(content="html { font-size: 200% !important }")
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                self.assertTrue(page.locator(".grid button").evaluate_all(
                    "buttons => buttons.every(b => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.scrollWidth <= b.clientWidth)"))
                page.locator("#ends button").last.tap()
                page.locator("#tiles button").last.tap()
                self.assertTrue(page.locator("output").inner_text().startswith("18 "))

    def test_manual_counter(self):
        page = self.page(width=320, js=False)
        page.goto(ORIGIN + COUNTER)
        self.assertTrue(page.locator("#counter").is_hidden())
        self.assertTrue(page.get_by_text("26 puntos", exact=True).is_visible())
        page.get_by_role("link", name="Ver una tranca paso a paso").tap()
        page.wait_for_url(ORIGIN + GUIDE + "#tranca")
        page.locator("summary").tap()
        self.assertTrue(page.get_by_text("4 + 5 = 9 puntos", exact=True).is_visible())

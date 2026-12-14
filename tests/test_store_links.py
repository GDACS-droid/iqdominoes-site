"""Campaign-tag check for App Store and Google Play links.

Run: python3 -m unittest -v tests.test_store_links
Set REQUIRE_REAL_TOKEN=1 to also fail while a PT_TOKEN placeholder remains.
"""
import html
import os
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGNS = {
    "site-home-en", "site-home-es", "site-get", "site-download", "site-features",
    "site-howto", "site-howto-es", "site-counter", "site-counter-es", "site-about", "site-press", "join-landing",
}
LDJSON = re.compile(r"<script[^>]*application/ld\+json[^>]*>.*?</script>", re.S | re.I)
STORE_URL = re.compile(r"https://(?:apps\.apple\.com|play\.google\.com)[^\"'\s<>)]*")


def site_files():
    skip = {".git", "node_modules"}
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and not skip & set(path.relative_to(ROOT).parts) \
                and path.suffix in {".html", ".js", ".json", ".webmanifest", ".xml"}:
            yield path


def store_links():
    """Yield (file, url) for every followable store link (JSON-LD excluded)."""
    for path in site_files():
        text = LDJSON.sub("", path.read_text(encoding="utf-8", errors="replace"))
        for match in STORE_URL.finditer(text):
            yield path.relative_to(ROOT), html.unescape(match.group(0))


def tag_problems(url):
    """Return a list of problems with one link; campaign is returned too."""
    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    problems, campaign = [], None
    if parsed.netloc == "apps.apple.com":
        if query.get("action") == ["write-review"]:
            return [], None
        if url.endswith("ct="):  # built in script; the campaign is appended
            return [], "dynamic"
        if "pt" not in query:
            problems.append("missing pt")
        campaign = (query.get("ct") or [None])[0]
        if not campaign:
            problems.append("missing ct")
    else:
        # parse_qs already decodes once: referrer holds utm_source=...&utm_medium=...
        raw = parsed.query
        if "referrer=" not in raw:
            return ["missing referrer"], None
        if raw.endswith("%3D"):  # built in script; the campaign is appended
            return [], "dynamic"
        ref = parse_qs((query.get("referrer") or [""])[0])
        if ref.get("utm_source", [""])[0] not in {"site", "join"}:
            problems.append("bad utm_source")
        if ref.get("utm_medium") != ["web"]:
            problems.append("bad utm_medium")
        campaign = (ref.get("utm_campaign") or [None])[0]
        if not campaign:
            problems.append("missing utm_campaign")
        if "id=com.iqdominoes.app" not in raw:
            problems.append("missing id")
    return problems, campaign


class StoreLinkTests(unittest.TestCase):
    def test_links_found(self):
        self.assertGreater(len(list(store_links())), 10)

    def test_every_link_is_tagged_with_a_known_short_campaign(self):
        errors = []
        for path, url in store_links():
            problems, campaign = tag_problems(url)
            if campaign == "dynamic":
                continue
            if campaign is not None:
                if campaign not in CAMPAIGNS:
                    problems.append(f"unknown campaign {campaign!r}")
                if len(campaign) > 30:
                    problems.append("campaign longer than 30 characters")
            if problems:
                errors.append(f"{path}: {url}: {', '.join(problems)}")
        self.assertEqual(errors, [])

    def test_guide_and_counter_store_campaigns(self):
        for prefix, suffix in (("", ""), ("es/", "-es")):
            for route, campaign in (("how-to-play", "site-howto"), ("pip-counter", "site-counter")):
                path = Path(f"{prefix}{route}/index.html")
                found = {(urlparse(url).hostname, tag_problems(url)[1])
                         for source, url in store_links() if source == path}
                self.assertEqual(found, {(store, campaign + suffix)
                                         for store in ("apps.apple.com", "play.google.com")}, path)

    def test_get_page_builds_known_campaigns_in_script(self):
        text = (ROOT / "get/index.html").read_text(encoding="utf-8")
        self.assertIn("CAMPAIGN = isJoin ? 'join-landing' : 'site-get'", text)
        self.assertTrue({"join-landing", "site-get"} <= CAMPAIGNS)

    @unittest.skipUnless(os.environ.get("REQUIRE_REAL_TOKEN") == "1",
                         "set REQUIRE_REAL_TOKEN=1 to require the real provider token")
    def test_no_placeholder_token_remains(self):
        left = [str(p.relative_to(ROOT)) for p in site_files()
                if "PT_TOKEN" in p.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()

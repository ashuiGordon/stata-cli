"""Offline checks for the project website as served from a GitHub Pages subpath."""

import json
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit


DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = "https://ashuigordon.github.io/stata-cli/"
LANGUAGES = {"en": "", "zh-Hans": "zh/"}
ROUTES = ("", "guides/agents/", "guides/python/", "guides/benchmarks/")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.language = None
        self.canonicals = []
        self.alternates = []
        self.ids = []
        self.links = []
        self.structured_data = []
        self.in_json = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.language = attrs.get("lang")
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "link" and attrs.get("rel") == "alternate" and "hreflang" in attrs:
            self.alternates.append((attrs["hreflang"], attrs.get("href")))
        if tag == "script":
            self.in_json = attrs.get("type") == "application/ld+json"
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "meta" and attrs.get("property") == "og:image":
            self.links.append(attrs["content"])
        self.links.extend(attrs[key] for key in ("href", "src") if key in attrs)

    def handle_data(self, data):
        if self.in_json:
            self.structured_data.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False


class DocsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {
            prefix + route: Page(DOCS / prefix / route / "index.html")
            for prefix in LANGUAGES.values() for route in ROUTES
        }

    def test_sitemap(self):
        tree = ET.parse(DOCS / "sitemap.xml")
        locations = [node.text for node in tree.findall(
            "sm:url/sm:loc", {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"})]
        self.assertCountEqual(locations, [BASE + path for path in self.pages])

    def test_page_metadata(self):
        for route in ROUTES:
            expected = {lang: BASE + prefix + route for lang, prefix in LANGUAGES.items()}
            expected["x-default"] = expected["en"]
            for lang, prefix in LANGUAGES.items():
                with self.subTest(page=prefix + route):
                    page = self.pages[prefix + route]
                    self.assertEqual(page.language, lang)
                    self.assertEqual(page.canonicals, [expected[lang]])
                    self.assertCountEqual(page.alternates, expected.items())
                    self.assertTrue(page.structured_data)
                    for block in page.structured_data:
                        data = json.loads(block)
                        self.assertIsInstance(data, (dict, list))
                        self.assertTrue(data)

    def test_local_links(self):
        for path, page in self.pages.items():
            with self.subTest(page=path):
                self.assertEqual(len(page.ids), len(set(page.ids)), "Duplicate HTML id")
            for link in page.links:
                self.check_link(path, link)
        for css in DOCS.rglob("*.css"):
            for link in re.findall(r"url\(\s*['\"]?([^'\")\s]+)", css.read_text(encoding="utf-8")):
                self.check_link(css.relative_to(DOCS).as_posix(), link)

    def check_link(self, source, link):
        with self.subTest(source=source, link=link):
            target = urlsplit(urljoin(BASE + source, link))
            root = urlsplit(BASE)
            if target.netloc != root.netloc:
                return
            self.assertTrue(target.path.startswith(root.path), "Link outside project path")
            path = unquote(target.path[len(root.path):]).removesuffix("index.html")
            if path in self.pages:
                if target.fragment:
                    self.assertIn(unquote(target.fragment), self.pages[path].ids)
            else:
                self.assertTrue((DOCS / path).is_file(), "Missing local file")

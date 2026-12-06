"""Regression tests for the catalog-driven MkDocs proxy name index."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "gen_proxy_index.py"


def entry(**overrides):
    result = {
        "id": "sample", "name": "Sample", "url": "https://example.com/project",
        "category": "desktop", "platforms": ["Windows", "Linux"],
        "desc": "官方项目说明。", "status": "公开仓库", "aliases": ["示例", "Sample App"],
        "version": "DO-NOT-RENDER-v123", "release_date": "DO-NOT-RENDER-DATE",
    }
    result.update(overrides)
    return result


class ProxyIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.catalog = self.root / "catalog.json"
        self.output = self.root / "index.md"

    def run_generator(self, entries, **catalog_fields):
        self.catalog.write_text(json.dumps({**catalog_fields, "entries": entries}, ensure_ascii=False), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--catalog", str(self.catalog), "--output", str(self.output)],
            text=True, capture_output=True, check=False,
        )

    def test_generates_mkdocs_page_with_preserved_content(self):
        result = self.run_generator([entry()])
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.output.read_text(encoding="utf-8")
        self.assertIn("title: 代理项目名称索引", text)
        self.assertIn("description: 1 个代理工具和项目的静态名称索引，按分类浏览与复制官方链接。", text)
        self.assertIn('tags:\n  - "储物间"\n  - "代理"', text)
        self.assertIn("[代理工具目录](../proxies/)", text)
        self.assertIn("## 桌面客户端", text)
        self.assertIn("- **[Sample](https://example.com/project)** — 官方项目说明。；别名：示例、Sample App `<Windows、Linux · 公开仓库>`", text)
        self.assertNotIn("DO-NOT-RENDER", text)
        self.assertNotIn("outline:", text)
        self.assertEqual(sum(line.startswith("- **[") for line in text.splitlines()), 1)

    def test_keeps_future_categories_and_deterministic_name_order(self):
        items = [entry(id="z", name="Zulu"), entry(id="future", name="Future", category="new-category"),
                 entry(id="a", name="alpha"), entry(id="tools", name="Tools", category="tools")]
        first = self.run_generator(items)
        self.assertEqual(first.returncode, 0, first.stderr)
        text = self.output.read_text(encoding="utf-8")
        self.assertIn("## 其他分类：new-category", text)
        self.assertIn("## 面板与订阅工具", text)
        self.assertLess(text.index("**[alpha]"), text.index("**[Zulu]"))
        self.assertEqual(sum(line.startswith("- **[") for line in text.splitlines()), len(items))
        second = self.run_generator(list(reversed(items)))
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(text, self.output.read_text(encoding="utf-8"))


    def test_rejects_invalid_catalog_without_replacing_existing_output(self):
        bad_catalogs = [
            ([entry(), entry()], "duplicate id"),
            ([entry(id="")], "id"),
            ([entry(url="javascript:alert(1)")], "URL"),
            ([entry(url="data:text/html,bad")], "URL"),
            ([entry(url="//example.com/path")], "URL"),
            ([entry(url="https://")], "URL"),
            ([entry(url="https://example.com/\\nattack")], "URL"),
            ([entry(url="https://example.com/\nattack")], "URL"),
            ([entry(url=" https://example.com")], "URL"),
            ([entry(platforms="Windows")], "platforms"),
            ([entry(aliases="alias")], "aliases"),
            ([entry(category=None)], "category"),
            ([], "non-empty"),
        ]
        for items, message in bad_catalogs:
            with self.subTest(items=items):
                self.output.write_text("KEEP VALID PAGE", encoding="utf-8")
                result = self.run_generator(items)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.output.read_text(encoding="utf-8"), "KEEP VALID PAGE")
                self.assertNotIn("Traceback", result.stderr)


    def test_escapes_untrusted_markdown_without_corrupting_aliases(self):
        import markdown
        from html.parser import HTMLParser

        class TextCollector(HTMLParser):
            def __init__(self):
                super().__init__()
                self.text = []
                self.links = []
                self.tags = []

            def handle_data(self, data):
                self.text.append(data)

            def handle_starttag(self, tag, attrs):
                self.tags.append(tag)
                if tag == "a":
                    self.links.append(dict(attrs).get("href"))

        item = entry(name=r"Name_[x]\\*", desc='<script>alert(1)</script> & *plain* [text](javascript:bad)\\nnext',
                     aliases=[r"A_[b]\\c", "a`b", "<img src=x>", "a&copy;", "a|b"],
                     platforms=["Win`dows"], status="status``value",
                     category="future[category]<svg>", url="https://example.com/a_(b)?x=1&y=2")
        result = self.run_generator([item])
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.output.read_text(encoding="utf-8")
        body = text.split("---", 2)[2]
        parsed = TextCollector()
        parsed.feed(markdown.markdown(body))
        visible = "".join(parsed.text)
        for value in [item["name"], *item["aliases"], *item["platforms"], item["status"], item["category"]]:
            self.assertIn(value, visible)
        self.assertIn(" ".join(item["desc"].split()), visible)
        self.assertIn(item["url"], parsed.links)
        self.assertNotIn("script", parsed.tags)
        self.assertNotIn("img", parsed.tags)
        self.assertNotIn("svg", parsed.tags)
        self.assertEqual(len(parsed.links), 2)
        self.assertEqual(sum(line.startswith("- **[") for line in text.splitlines()), 1)


    def test_default_catalog_renders_every_master_entry_once(self):
        import collections
        import markdown
        import xml.etree.ElementTree as ET

        master = SCRIPT.resolve().parents[1] / 'data/proxy_catalog.json'
        entries = json.loads(master.read_text(encoding="utf-8"))["entries"]
        result = subprocess.run([sys.executable, str(SCRIPT), "--output", str(self.output)],
                                text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.output.read_text(encoding="utf-8")
        body = text.split("---", 2)[2]
        rendered = ET.fromstring("<div>" + markdown.markdown(body) + "</div>")
        links = rendered.findall(".//li/strong/a")
        expected = collections.Counter((item["name"], item["url"]) for item in entries)
        actual = collections.Counter(("".join(link.itertext()), link.attrib["href"]) for link in links)
        self.assertEqual(actual, expected)
        self.assertEqual(len(links), len(entries))
        self.assertIn(f"静态索引 · {len(entries)} 个项目", text)

    def test_index_does_not_promise_search_in_every_build(self):
        result=self.run_generator([entry()])
        self.assertEqual(result.returncode,0,result.stderr)
        text=self.output.read_text()
        self.assertNotIn('支持全站搜索',text)
        self.assertIn('按分类浏览与复制官方链接',text)

    def test_malformed_json_preserves_existing_output(self):
        self.catalog.write_text("{broken-json", encoding="utf-8")
        self.output.write_text("KEEP VALID PAGE", encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--catalog", str(self.catalog),
                                 "--output", str(self.output)], text=True, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "KEEP VALID PAGE")
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()

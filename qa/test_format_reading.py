"""Reading-format regressions: presentation must not rewrite upstream facts."""
from html.parser import HTMLParser
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import markdown

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "format_reading.py"


def render(text):
    return markdown.markdown(text, extensions=["meta", "admonition", "attr_list", "md_in_html", "sane_lists", "pymdownx.details", "pymdownx.superfences"])


class DocumentFacts(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.targets = []
        self.headings = []
        self.list_depth = 0
        self.max_list_depth = 0
        self.list_items = 0
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.targets.append(attrs.get("href"))
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(tag)
        if tag in {"ul", "ol"}:
            self.list_depth += 1
            self.max_list_depth = max(self.max_list_depth, self.list_depth)
        if tag == "li":
            self.list_items += 1

    def handle_endtag(self, tag):
        if tag in {"ul", "ol"}:
            self.list_depth -= 1


class ReadingFormatTests(unittest.TestCase):
    def format(self, text, path):
        if not SCRIPT.exists():
            self.fail("reading formatter has not been implemented")
        spec = importlib.util.spec_from_file_location("format_reading", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.format_page(text, path)

    def test_imported_source_becomes_semantic_line_without_rewriting_words(self):
        source = "来源：[来源](https://example.com/?a=1&b=2) · 抓取于 2026-11-05 · 去重后 9 条"
        before = "---\ntitle: 标题\n---\n\n# 标题\n\n*" + source + "*\n\n## 分类\n\n- [项目](<https://example.com/project>)\n"
        after = self.format(before, "imported/example.md")
        self.assertIn('<div class="bmk-source" markdown="1">\n' + source + '\n</div>', after)
        self.assertIn('<div class="bmk-source">\n<p>来源：<a href=', render(after))
        self.assertNotIn("<em>", render(after))
        self.assertTrue(after.endswith("## 分类\n\n- [项目](<https://example.com/project>)\n"))
        self.assertEqual(self.format(after, "imported/example.md"), after)

    def test_archive_and_offline_source_keep_dates_labels_copyright_and_headings(self):
        cases = [
            ("archive/site/example/index.md", "> 原文：[冲浪笔记](https://example.com/a/) · 抓取于 2026-11-05 · 内容版权归原作者，此处仅作个人索引归档。"),
            ("more/axu.md", "*来源：夸克网盘「🔖 网站书签」分享包 · 阿虚同学书签导出 · 2,184 条 · 整理于 2026-11-03*"),
        ]
        for path, source in cases:
            with self.subTest(path=path):
                before = source + "\n\n数据日期 2026-09-11\n\n# 原标题\n\n## 子标题\n"
                after = self.format(before, path)
                plain = source.removeprefix("> ").strip("*")
                self.assertIn('<div class="bmk-source" markdown="1">\n' + plain + '\n</div>', after)
                self.assertIn("<h1>原标题</h1>", render(after))
                self.assertNotIn("<blockquote>", render(after))
                self.assertEqual(self.format(after, path), after)
                self.assertTrue(after.endswith("数据日期 2026-09-11\n\n# 原标题\n\n## 子标题\n"))

    def test_proxy_index_metadata_is_plain_text_in_the_same_native_list_item(self):
        before = "# 名称索引\n\n- **[One](https://example.com/one?a=1&b=2)** — 原说明；别名：A、B `<Windows、macOS · 公开仓库>`\n- **[Two](https://example.com/two)** — 另一说明 `<A&B、_test_ · 已归档>`\n"
        after = self.format(before, "proxies-index.md")
        self.assertIn('原说明；别名：A、B\n    <span class="bmk-entry-meta">Windows、macOS · 公开仓库</span>', after)
        html = render(after)
        self.assertEqual(html.count("<ul>"), 1)
        self.assertEqual(html.count("<li>"), 2)
        self.assertEqual(html.count('class="bmk-entry-meta"'), 2)
        self.assertNotIn("<code>", html)
        self.assertNotIn("<em>", html)
        self.assertIn("A&amp;B", html)
        self.assertEqual(self.format(after, "proxies-index.md"), after)
        self.assertEqual(self.format(before, "imported/unrelated.md"), before)

    def test_code_frontmatter_comments_and_existing_source_wrappers_are_untouched(self):
        source = "*来源：[示例](https://example.com) · 抓取于 2026-11-05*"
        samples = [
            "---\nexample: |\n  " + source + "\n---\n",
            "````md\n" + source + "\n```\n````\n",
            "~~~md\n" + source + "\n~~~\n",
            "<!--\n" + source + "\n-->\n",
            '<span class="source-meta">\n\n' + source + '\n\n</span>\n',
            '<div class="legacy-source" markdown="1">\n\n' + source + '\n\n</div>\n',
            '<div class="bmk-source" markdown="1">\n\n' + source + '\n\n</div>\n',
            "`multiline\n" + source + "\ncode`\n",
            source + "\ncontinued paragraph must remain intact\n",
            "*来源：这句话没有生成器日期标记*\n",
        ]
        for before in samples:
            with self.subTest(before=before):
                self.assertEqual(self.format(before, "imported/example.md"), before)
        index = '- **[Example](https://example.com)** — 说明 `<Windows · 公开仓库>`'
        for fence in ["```", "~~~~"]:
            before = fence + "md\n" + index + "\n" + fence + "\n"
            self.assertEqual(self.format(before, "proxies-index.md"), before)

    def test_offline_import_date_remains_an_import_not_a_new_crawl(self):
        before = "*来源：自行授权提供的离线书签 · 导入于 2026-10-31 · 去重后 446 条*\n"
        after = self.format(before, "imported/rc-bm.md")
        self.assertIn('class="bmk-source"', after)
        self.assertIn("导入于 2026-10-31", after)
        self.assertNotIn("抓取于", after)
        self.assertIn(before.strip()[1:-1], after)

    def test_nested_lists_details_and_all_rendered_targets_survive(self):
        before = "# 标题\n\n*来源：[原站](https://example.com/?q=one&x=two) · 抓取于 2026-11-05*\n\n## 分类\n\n- **父项**\n    - [子项](<https://example.com/a_(b)>)\n        - [孙项](../relative/#fragment)\n\n??? note \"更多\"\n\n    - [折叠](https://example.com/details)\n\n```md\n[代码里的链接](https://not-a-link.example)\n```\n"
        after = self.format(before, "imported/nested.md")
        original = DocumentFacts(render(before))
        formatted = DocumentFacts(render(after))
        self.assertEqual(formatted.targets, original.targets)
        self.assertEqual(formatted.headings, original.headings)
        self.assertEqual(formatted.list_items, original.list_items)
        self.assertEqual(formatted.max_list_depth, 3)
        self.assertIn("<details", render(after))
        self.assertEqual(before.split("```md", 1)[1], after.split("```md", 1)[1])
        self.assertEqual(self.format(after, "imported/nested.md"), after)

    def test_representative_pages_preserve_rendered_links_headings_and_native_lists(self):
        paths = ["imported/xs-skyi.md", "archive/chonglangbiji/scenarios/ssh-over-proxy/index.md", "proxies-index.md", "more/axu.md"]
        for relative in paths:
            with self.subTest(relative=relative):
                before = (ROOT / "docs" / relative).read_text(encoding="utf-8")
                after = self.format(before, relative)
                original = DocumentFacts(render(before))
                formatted = DocumentFacts(render(after))
                self.assertEqual(formatted.targets, original.targets)
                self.assertEqual(formatted.headings, original.headings)
                self.assertEqual(formatted.list_items, original.list_items)
                self.assertEqual(formatted.max_list_depth, original.max_list_depth)
                self.assertEqual(self.format(after, relative), after)

    def test_cli_dry_run_apply_idempotence_and_missing_docs_root(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            docs = Path(temp) / "docs"
            page = docs / "more" / "offline.md"
            page.parent.mkdir(parents=True)
            original = "# 标题\r\n\r\n*来源：离线快照 · 整理于 2026-11-03*\r\n"
            page.write_bytes(original.encode())
            other = docs / "unrelated.md"
            other.write_text("# 不改\n", encoding="utf-8")
            args = [sys.executable, "-B", str(SCRIPT), "--docs-dir", str(docs)]
            dry = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("changed=1", dry.stdout)
            self.assertEqual(page.read_bytes(), original.encode())
            applied = subprocess.run(args + ["--apply"], capture_output=True, text=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertIn("changed=1", applied.stdout)
            expected = self.format(original, "more/offline.md")
            self.assertEqual(page.read_bytes(), expected.encode())
            again = subprocess.run(args + ["--apply"], capture_output=True, text=True)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertIn("changed=0", again.stdout)
            self.assertEqual(other.read_text(), "# 不改\n")
            missing = subprocess.run(args[:-1] + [str(docs / "missing")], capture_output=True, text=True)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("docs directory", missing.stderr)


if __name__ == "__main__":
    unittest.main()

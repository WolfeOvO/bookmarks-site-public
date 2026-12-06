"""Detail navigation regressions; production config is only ever read."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MASTER = Path('/srv/wiki/scripts/proxy_catalog.json')
CATS = ('desktop', 'android', 'apple', 'special', 'router', 'root', 'core',
        'tunnel', 'browser', 'tools', 'rules')


def generator():
    path = ROOT / 'scripts/gen_detail_nav.py'
    assert path.exists(), 'Missing detail-nav generator'
    spec = importlib.util.spec_from_file_location('gen_detail_nav', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DetailNavTests(unittest.TestCase):
    def tempdir(self):
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def fixture(self, entries):
        root = self.tempdir()
        docs = root / 'docs'
        for cat in CATS:
            page = docs / f'proxies/{cat}.md'
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text('# category\n')
        for entry in entries:
            page = docs / f'proxies/d/{entry["id"]}.md'
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text('# detail\n')
        config = root / 'mkdocs.yml'
        config.write_text('site_url: !ENV [SITE_URL, example]\nnav:\n'
                          '  - 代理工具:\n      - 客户端:\n' + ''.join(
            f'          - Label {cat}: proxies/{cat}.md\n' for cat in CATS
        ) + '  - 资料档案:\n      - 保持原样: archive/index.md\n')
        catalog = root / 'catalog.json'
        catalog.write_text(json.dumps({'entries': entries}))
        return docs, config, catalog

    def test_real_master_every_detail_once_in_own_category_only(self):
        mod = generator()
        self.assertEqual(set(mod.CATEGORIES), set(CATS))
        config = self.tempdir() / 'mkdocs.yml'
        original = (ROOT / 'mkdocs.yml').read_text()
        config.write_text(original)
        entries = json.loads(MASTER.read_text())['entries']
        mod.generate(ROOT / 'docs', config, MASTER)
        result = config.read_text()
        actual = re.findall(r': (proxies/d/[^\s]+\.md)$', result, re.M)
        self.assertCountEqual(actual, [f'proxies/d/{e["id"]}.md' for e in entries])
        for cat in CATS:
            overview = f'proxies/{cat}.md'
            block = re.search(r'^( +)- (.+):\n\1    - 分类总览: ' +
                              re.escape(overview) + r'\n((?:\1    - .*\n)*)', result, re.M)
            self.assertIsNotNone(block, cat)
            paths = re.findall(r': (proxies/d/[^\s]+\.md)', block.group(3))
            self.assertEqual(paths, [f'proxies/d/{e["id"]}.md' for e in entries
                                     if e['category'] == cat])
            # Collapse owned mapping back to prove all other YAML is untouched.
            result = result.replace(block.group(0),
                                    f'{block.group(1)}- {block.group(2)}: {overview}\n')
        def collapse_owned(text):
            for cat in CATS:
                overview=f'proxies/{cat}.md'
                pattern=r'^( +)- (.+):\n\1    - 分类总览: '+re.escape(overview)+r'\n(?:\1    - .*\n)*'
                text=re.sub(pattern,lambda m:f'{m.group(1)}- {m.group(2)}: {overview}\n',text,flags=re.M)
            return text
        self.assertEqual(result, collapse_owned(original))
        first = config.read_bytes()
        mod.generate(ROOT / 'docs', config, MASTER)
        self.assertEqual(config.read_bytes(), first)

    def test_new_entry_and_category_move_are_refreshed_idempotently(self):
        mod = generator()
        entries = [{'id': 'Keep.Case', 'name': 'Yes: # [quoted]', 'category': 'desktop'}]
        docs, config, catalog = self.fixture(entries)
        mod.generate(docs, config, catalog)
        entries[0]['category'] = 'android'
        entries.append({'id': 'new-item', 'name': 'New item', 'category': 'desktop'})
        (docs / 'proxies/d/new-item.md').write_text('# New\n')
        catalog.write_text(json.dumps({'entries': entries}))
        mod.generate(docs, config, catalog)
        output = config.read_text()
        self.assertEqual(output.count('proxies/d/Keep.Case.md'), 1)
        self.assertEqual(output.count('proxies/d/new-item.md'), 1)
        self.assertIn('Label android:\n              - 分类总览: proxies/android.md\n'
                      '              - "Yes: # [quoted]": proxies/d/Keep.Case.md', output)
        before = config.stat().st_mtime_ns
        mod.generate(docs, config, catalog)
        self.assertEqual(config.stat().st_mtime_ns, before)

    def test_cli_runs_against_temporary_config_only(self):
        docs, config, catalog = self.fixture([
            {'id': 'Cli.Exact', 'name': 'CLI: name', 'category': 'tools'}])
        result = subprocess.run([
            sys.executable, '-B', str(ROOT / 'scripts/gen_detail_nav.py'),
            '--docs', str(docs), '--config', str(config), '--catalog', str(catalog)
        ], capture_output=True, text=True, check=True)
        self.assertIn('DETAIL_NAV_OK: 1 details, 11 categories', result.stdout)
        self.assertEqual(config.read_text().count('proxies/d/Cli.Exact.md'), 1)

    def test_missing_or_duplicate_mapping_does_not_write(self):
        for kind in ('missing', 'duplicate'):
            with self.subTest(kind=kind):
                docs, config, catalog = self.fixture([])
                original = config.read_text()
                line = '          - Label desktop: proxies/desktop.md\n'
                config.write_text(original.replace(line, '' if kind == 'missing' else line * 2))
                before = config.read_bytes()
                with self.assertRaises(ValueError):
                    generator().generate(docs, config, catalog)
                self.assertEqual(config.read_bytes(), before)

    def test_invalid_source_or_missing_pages_never_write_config(self):
        for kind in ('unknown', 'missing-detail', 'missing-category', 'duplicate-id', 'unsafe-id'):
            with self.subTest(kind=kind):
                entries = [{'id': 'valid', 'name': 'Valid', 'category': 'desktop'}]
                docs, config, catalog = self.fixture(entries)
                if kind == 'unknown':
                    entries[0]['category'] = 'future-category'
                elif kind == 'missing-detail':
                    (docs / 'proxies/d/valid.md').unlink()
                elif kind == 'missing-category':
                    (docs / 'proxies/core.md').unlink()
                elif kind == 'duplicate-id':
                    entries.append(dict(entries[0]))
                else:
                    entries[0]['id'] = '../valid'
                catalog.write_text(json.dumps({'entries': entries}))
                before = config.read_bytes()
                with self.assertRaises(ValueError):
                    generator().generate(docs, config, catalog)
                self.assertEqual(config.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()

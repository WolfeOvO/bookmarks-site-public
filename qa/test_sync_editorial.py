"""Editorial synchronization: run with python3 -B -m unittest discover -s qa -p test_sync_editorial.py."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/sync_editorial.py'
SCRATCH = Path('/home/build/.hermes/cache/scratch')


class EditorialTests(unittest.TestCase):
    def test_cli_exists_and_exposes_explicit_apply(self):
        self.assertTrue(SCRIPT.exists(), 'missing editorial CLI')
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), '--help'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--docs-dir', result.stdout)
        self.assertIn('--apply', result.stdout)

    def test_real_docs_generate_current_counts_and_native_structure(self):
        self.assertTrue(SCRIPT.exists())
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            docs.mkdir()
            for name in ('index.md', 'about.md', 'xiaoshuai/index.md'):
                target = docs / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / 'docs' / name, target)
            originals = {p.relative_to(docs): p.read_bytes() for p in docs.rglob('*.md')}
            command = [sys.executable, '-B', str(SCRIPT), '--docs-dir', str(docs),
                       '--source-docs-dir', str(ROOT / 'docs')]
            dry = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            import json
            catalog_count = len(json.loads(Path('/srv/wiki/scripts/proxy_catalog.json').read_text())['entries'])
            self.assertIn(str(catalog_count), dry.stdout)
            self.assertEqual(originals, {p.relative_to(docs): p.read_bytes() for p in docs.rglob('*.md')})
            result = subprocess.run(command + ['--apply'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            import json
            import re
            catalog = json.loads(Path('/srv/wiki/scripts/proxy_catalog.json').read_text())
            total = len(catalog['entries'])
            home = (docs / 'index.md').read_text()
            about = (docs / 'about.md').read_text()
            xs = (docs / 'xiaoshuai/index.md').read_text()
            self.assertIn(f'{total} 项', home)
            self.assertIn(f'{total} 项', about)
            imported_total = sum(int(re.search(r'去重后 ([\d,]+) 条', p.read_text()).group(1).replace(',', ''))
                                 for p in (ROOT / 'docs/imported').glob('xs-*.md'))
            self.assertIn(f'{imported_total:,} 条', xs)
            self.assertIn(f'{imported_total} 条', home)
            self.assertEqual(len(re.findall(r'^## ', home, re.M)), 3)
            self.assertEqual(home.count('<div class="grid cards" markdown>'), 3)
            self.assertIn('\n:   ', about)
            for native in ('!!! info', '!!! tip', '!!! warning', '\n1. '):
                self.assertIn(native, about)
            for stale in ('逐条实测收录', '链接均经真实可达性核验', '可按名称、核心、平台或用途筛选',
                          '全站搜索包含 247', '* **Note**'):
                self.assertNotIn(stale, home + about + xs)
            self.assertNotIn('Ctrl', home + about + xs)
            links = lambda s: set(re.findall(r'\]\(([^)]+)\)', s))
            old_home = originals[Path('index.md')].decode()
            expected = links(old_home) - {'https://gamelib.example.com/', 'archive/ygpy/', 'archive/xszn/', 'https://ygpy.net/', 'https://xszn.org/zh/'}
            expected.add('https://games.example.com/')
            self.assertTrue(expected <= links(home))
            self.assertTrue(links(originals[Path('about.md')].decode()) <= links(about))
            self.assertTrue(links(originals[Path('xiaoshuai/index.md')].decode()) <= links(xs))
            self.assertIn('未逐条复核可达性', about)
            self.assertIn('离线快照', about)
            self.assertIn('App Store', about)
            self.assertIn('Telegram', about)
            for name, text in [('index.md', home), ('about.md', about)]:
                (docs / name).write_text(text + '\n人工补充，不应覆盖。\n')
            before = {p.relative_to(docs): p.read_bytes() for p in docs.rglob('*.md')}
            again = subprocess.run(command + ['--apply'], capture_output=True, text=True)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual(before, {p.relative_to(docs): p.read_bytes() for p in docs.rglob('*.md')})
            self.assertIn('unchanged', again.stdout)

    def load_script(self):
        spec = importlib.util.spec_from_file_location('sync_editorial_under_test', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def stage(self, docs):
        for name in ('index.md', 'about.md', 'xiaoshuai/index.md'):
            target = docs / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'docs' / name, target)

    def test_staged_source_line_wins_over_fallback_and_stale_frontmatter(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            source = docs / 'imported/xs-gongzimo.md'
            source.parent.mkdir()
            source.write_text('---\ndescription: 去重后 999999 条\n---\n\n# Author\n\n'
                              '*来源：fixture · 去重后 42 条*\n\n## One\n\n### Nested\n\n## Two\n')
            unrelated = docs / 'manual.md'
            unrelated.write_text('Leave me untouched.')
            source_before = source.read_bytes()
            result = module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertEqual(result['counts']['authors']['xs-gongzimo'], {'count': 42, 'sections': 2})
            self.assertEqual(source.read_bytes(), source_before)
            self.assertEqual(unrelated.read_text(), 'Leave me untouched.')
            self.assertIn('42 条 · 2 个顶层小节', (docs / 'xiaoshuai/index.md').read_text())
            self.assertEqual(set(result['changed']), {'index.md', 'about.md', 'xiaoshuai/index.md'})

    def test_source_with_missing_count_fails_before_any_write(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            source = docs / 'imported/xs-gongzimo.md'
            source.parent.mkdir()
            source.write_text('---\ntitle: Missing count\n---\n\n# Author\n\nNo source count.\n')
            before = {p: p.read_bytes() for p in docs.rglob('*.md')}
            with self.assertRaises(ValueError):
                module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertEqual(before, {p: p.read_bytes() for p in docs.rglob('*.md')})

    def test_unknown_unmarked_body_refuses_bulk_migration(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            about = docs / 'about.md'
            about.write_text('---\ntitle: About\n---\n\n# Manually revised about\n\nNew manual paragraph.\n')
            before = {p: p.read_bytes() for p in docs.rglob('*.md')}
            with self.assertRaisesRegex(ValueError, 'manual edits preserved'):
                module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertEqual(before, {p: p.read_bytes() for p in docs.rglob('*.md')})

    def test_manual_card_outside_owned_home_is_not_copied_into_generated_cards(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            module.synchronize(docs, ROOT / 'docs', apply=True)
            path = docs / 'index.md'
            manual = '\n## 人工入口\n\n<div class="grid cards" markdown>\n\n-   Custom\n\n    [Manual](https://example.org/)\n\n</div>\n'
            path.write_text(path.read_text() + manual)
            before = path.read_bytes()
            module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertEqual(path.read_bytes(), before)

    def test_encyclopedia_card_count_tracks_staged_source(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            (docs / 'wikimedia.md').write_text('---\ntitle: Wikimedia\n---\n\n# Wikimedia\n\n*共 23 部 · 20 个译本*\n')
            module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertIn('23 部 · 20 译本', (docs / 'index.md').read_text())

    def test_semantic_source_wrapper_preserves_count_provenance(self):
        module = self.load_script()
        text = ('---\ndescription: 去重后 9999 条\n---\n\n# Author\n\n'
                '<div class="bmk-source" markdown="1">\n'
                '来源：fixture · 去重后 42 条\n</div>\n\n## Section\n')
        self.assertEqual(module.heading_count(text, r'去重后 ([\d,]+) 条'), 42)

    def test_external_symlink_target_is_never_written(self):
        module = self.load_script()
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            docs = Path(tmp) / 'docs'
            self.stage(docs)
            external = Path(tmp) / 'outside.md'
            external.write_bytes((docs / 'about.md').read_bytes())
            before = external.read_bytes()
            (docs / 'about.md').unlink()
            (docs / 'about.md').symlink_to(external)
            with self.assertRaisesRegex(ValueError, 'refusing external/symlink'):
                module.synchronize(docs, ROOT / 'docs', apply=True)
            self.assertEqual(external.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()

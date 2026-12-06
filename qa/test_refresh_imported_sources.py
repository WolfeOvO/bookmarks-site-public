#!/usr/bin/env python3
"""Safe imported-source refresh regression tests (unittest, no live requests)."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ImporterTests(unittest.TestCase):
    def test_new_topic_file_and_college_links_are_generated(self):
        mod = load('import_external')
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp)/'src', Path(tmp)/'out'
            shutil.copytree(ROOT/'import-src', src)
            html = ('<html><title>New topic</title><article><h2>Links</h2>'
                    '<table><tr><td><a href="https://example.org/new-topic">New topic site</a></td>'
                    '<td>New description</td></tr></table></article></html>')
            (src/'runningcheese/cn/s45.html').write_text(html)
            (src/'runningcheese/rc_c.html').write_text(html)
            mod.generate(src, out, '2030-01-02', outputs=['rc-search-topics.md', 'rc-college.md'])
            self.assertIn('New topic site', (out/'rc-search-topics.md').read_text())
            self.assertIn('New topic site', (out/'rc-college.md').read_text())
            self.assertNotIn('占位页', (out/'rc-college.md').read_text())

    def test_staged_generator_preserves_unknown_files_and_uses_four_spaces(self):
        mod = load('import_external')
        self.assertTrue(callable(getattr(mod, 'generate', None)), 'staged generator API missing')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'manual.md').write_text('# keep')
            mod.generate(ROOT / 'import-src', out, '2030-01-02', outputs=['xs-skyi.md'])
            text = (out / 'xs-skyi.md').read_text()
            self.assertIn('抓取于 2030-01-02', text)
            self.assertEqual((out / 'manual.md').read_text(), '# keep')
            self.assertEqual(mod.bullet({'title': 'Child', 'url': 'https://example.org'}, 1),
                             '    - [Child](<https://example.org>)')


class RefreshTests(unittest.TestCase):
    def test_production_staging_and_report_targets_are_rejected_before_fetch(self):
        mod = load('refresh_imported_sources')
        calls = []
        with self.assertRaises(ValueError):
            mod.refresh(ROOT/'docs/imported/stage', fetch=lambda u: calls.append(u))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                mod.refresh(Path(tmp), report_path=ROOT/'docs/imported/report.json',
                            fetch=lambda u: calls.append(u))
        self.assertEqual(calls, [])

    def test_topic_coverage_matches_consumed_tables_not_navigation_tables(self):
        mod = load('refresh_imported_sources')
        def fetch(url):
            if url.startswith(mod.CN_BASE+'/s'):
                slug = url.rsplit('/', 1)[-1]
                if slug in {'s41', 's42'}:
                    raise mod.RefreshError('HTTP 404')
                path = ROOT/'import-src/runningcheese'
                return (path/'rc_cn_s02.html' if slug == 's02' else path/f'cn/{slug}.html').read_text()
            raise RuntimeError('fixture unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.refresh(Path(tmp), fetch=fetch)
            topics = next(s for s in report['sources'] if s['id'] == 'rc:topics')
            self.assertEqual(topics['status'], 'refreshed')
            self.assertEqual(len(topics['table_pages']), 18)
            self.assertEqual(topics['tutorial_pages'], ['s07', 's21'])
            self.assertIn('rc-search-topics.md', report['promotable_outputs'])

    def test_existing_zero_entry_pages_do_not_prevent_fetching_all_author_pages(self):
        mod = load('refresh_imported_sources')
        calls = []
        def fetch(url):
            calls.append(url)
            if '/api/public/user/' in url:
                user = url.split('/')[-2]
                return (ROOT/f'import-src/xiaoshuai/pages_{user}.json').read_text()
            if '/api/rendered-page/' in url:
                user, page_id = url.split('/')[-2:]
                return (ROOT/f'import-src/xiaoshuai/html/{user}__{page_id}.html').read_text()
            raise RuntimeError('fixture unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.refresh(Path(tmp), fetch=fetch)
            xs = [s for s in report['sources'] if s['id'].startswith('xs:')]
            self.assertTrue(all(s['status'] == 'refreshed' for s in xs),
                            [(s['id'], s.get('error')) for s in xs])
            self.assertEqual(len([u for u in calls if '/api/rendered-page/' in u]), 19)

    def test_topic_validation_failure_keeps_entire_aggregate_and_raw(self):
        mod = load('refresh_imported_sources')
        def fetch(url):
            if url.startswith(mod.CN_BASE+'/s') and not url.endswith('/s02'):
                slug = url.rsplit('/', 1)[-1]
                if slug in {'s41', 's42'}:
                    raise mod.RefreshError('HTTP 404')
                if slug == 's18':
                    return '<article>upstream login wall</article>'
                return (ROOT/f'import-src/runningcheese/cn/{slug}.html').read_text()
            raise RuntimeError('fixture unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.refresh(Path(tmp), fetch=fetch)
            raw, out = Path(report['raw_path']), Path(report['generated_path'])
            self.assertEqual((out/'rc-search-topics.md').read_bytes(),
                             (ROOT/'docs/imported/rc-search-topics.md').read_bytes())
            self.assertEqual((raw/'runningcheese/cn/s18.html').read_bytes(),
                             (ROOT/'import-src/runningcheese/cn/s18.html').read_bytes())
            topics = next(s for s in report['sources'] if s['id'] == 'rc:topics')
            self.assertEqual(topics['status'], 'error')
            self.assertEqual(topics['gone_404'], ['s41', 's42'])
            self.assertEqual(len(topics['requests']), 22)

    def test_disappeared_author_page_keeps_previous_snapshot(self):
        mod = load('refresh_imported_sources')
        old_index = json.loads((ROOT/'import-src/xiaoshuai/pages_gongzimo.json').read_text())
        known = [p for p in old_index if p.get('page_type') == 'bookmark']
        self.assertGreater(len(known), 1)
        remaining = known[-1:]
        def fetch(url):
            if '/api/public/user/gongzimo/' in url:
                return json.dumps(remaining)
            if '/api/rendered-page/gongzimo/' in url:
                page_id = url.rsplit('/', 1)[-1]
                return (ROOT/f'import-src/xiaoshuai/html/gongzimo__{page_id}.html').read_text()
            raise RuntimeError('unrelated fixture source')
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.refresh(Path(tmp), fetch=fetch)
            source = next(s for s in report['sources'] if s['id'] == 'xs:gongzimo')
            self.assertEqual(source['status'], 'error')
            self.assertTrue(source['retained_previous'])
            self.assertNotIn('xs-gongzimo.md', report['promotable_outputs'])
            self.assertEqual(set(source['removed_pages']), {p['page_id'] for p in known[:-1]})
            self.assertEqual((Path(report['raw_path'])/'xiaoshuai/pages_gongzimo.json').read_bytes(),
                             (ROOT/'import-src/xiaoshuai/pages_gongzimo.json').read_bytes())
            self.assertEqual((Path(report['generated_path'])/'xs-gongzimo.md').read_bytes(),
                             (ROOT/'docs/imported/xs-gongzimo.md').read_bytes())

    def test_new_author_pages_are_fetched_and_failed_author_is_unchanged(self):
        script = ROOT / 'scripts/refresh_imported_sources.py'
        self.assertTrue(script.exists(), 'network refresh implementation missing')
        mod = load('refresh_imported_sources')
        calls = []
        def fetch(url):
            calls.append(url)
            if '/api/public/user/' in url:
                user = url.split('/')[-2]
                # Add a page without deleting the existing author index. A
                # replacement-only fixture is intentionally blocked now.
                previous = json.loads((ROOT/f'import-src/xiaoshuai/pages_{user}.json').read_text())
                return json.dumps(previous + [{'page_type': 'bookmark', 'page_id': 'new_page', 'title': 'New'}])
            if '/api/rendered-page/' in url:
                user, page_id = url.split('/')[-2:]
                if user == 'xiaoshuai':
                    raise RuntimeError('network failure with a secret body')
                if page_id == 'new_page':
                    return json.dumps({'html_content': '<p><a href="https://example.org/new">New link</a></p>'})
                return (ROOT/f'import-src/xiaoshuai/html/{user}__{page_id}.html').read_text()
            raise RuntimeError('unavailable fixture')
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.refresh(Path(tmp), source_dir=ROOT/'import-src',
                                 existing_output_dir=ROOT/'docs/imported', fetch=fetch)
            raw, generated = Path(report['raw_path']), Path(report['generated_path'])
            self.assertIn('New link', (generated/'xs-skyi.md').read_text())
            self.assertTrue((raw/'xiaoshuai/html/skyi__new_page.html').exists())
            self.assertEqual((generated/'xs-xiaoshuai.md').read_bytes(),
                             (ROOT/'docs/imported/xs-xiaoshuai.md').read_bytes())
            self.assertEqual((raw/'xiaoshuai/pages_xiaoshuai.json').read_bytes(),
                             (ROOT/'import-src/xiaoshuai/pages_xiaoshuai.json').read_bytes())
            self.assertTrue(any('s18' in u for u in calls))
            self.assertTrue(any('s22' in u for u in calls))
            self.assertNotIn('secret body', str(report))
            self.assertTrue(report['errors'])
            self.assertEqual(len([s for s in report['sources'] if s['id'].startswith('xs:')]), 7)
            self.assertEqual(report['output_dir'], report['generated_path'])
            self.assertEqual(report['raw_source_dir'], report['raw_path'])
            self.assertIn('xs-skyi.md', report['promotable_outputs'])
            self.assertNotIn('xs-xiaoshuai.md', report['promotable_outputs'])
            self.assertTrue(all(not p.startswith('rc-bm-') for p in report['promotable_outputs']))
            self.assertTrue(report['offline'])


if __name__ == '__main__':
    unittest.main()

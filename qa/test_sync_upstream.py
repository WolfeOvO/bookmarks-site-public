#!/usr/bin/env python3
"""Regression tests for safe upstream promotion; fixture data only."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'sync_upstream.py'

class PromotionTests(unittest.TestCase):
    def test_sourced_page_with_metadata_title_and_original_h2_does_not_need_fake_h1(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'stage/archive').mkdir(parents=True)
            (root/'docs').mkdir()
            source='---\ntitle: "原站标题"\nsource_url: https://ygpy.net/vpn/basics.html\n---\n## 上游真实段落\n\n正文。\n'
            (root/'stage/archive/short.md').write_text(source)
            changes=mod.plan_promotion(root/'stage',root/'docs',['archive/'])
            self.assertEqual([x['path'] for x in changes],['archive/short.md'])
            self.assertEqual((root/'stage/archive/short.md').read_text(),source)

    def test_archive_source_selection_uses_registry_and_rejects_unknown_sources(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'selected_archive_sites'), 'dynamic source selection is missing')
        self.assertEqual(mod.selected_archive_sites({}), [])
        with self.assertRaisesRegex(ValueError, 'link-only sources'):
            mod.selected_archive_sites({'requested_sites':['ygpy','xszn']})
        with self.assertRaisesRegex(ValueError, 'Unknown archive'):
            mod.selected_archive_sites({'requested_sites':['untrusted']})

    def test_plan_preserves_old_pages_and_ignores_tags_and_crawl_date_only_changes(self):
        self.assertTrue(SCRIPT.exists(), 'safe upstream coordinator is missing')
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            docs, stage = root/'docs', root/'stage'
            (docs/'archive').mkdir(parents=True)
            (stage/'archive').mkdir(parents=True)
            (docs/'archive/kept.md').write_text('# Old page\n')
            (docs/'archive/a.md').write_text('---\ntitle: One\ncrawled_at: 2026-11-02\ntags:\n  - 资料档案\n---\n# One\ncontent\n')
            (stage/'archive/a.md').write_text('---\ntitle: One\ncrawled_at: 2026-11-05\n---\n# One\ncontent\n')
            (stage/'archive/new.md').write_text('# New page\ncontent\n')
            plan = mod.plan_promotion(stage, docs, ['archive/'])
            self.assertEqual([x['path'] for x in plan], ['archive/new.md'])
            self.assertTrue((docs/'archive/kept.md').exists())

    def test_empty_or_out_of_scope_pages_cannot_replace_sources(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage/imported').mkdir(parents=True)
            (root/'docs').mkdir()
            p = root/'stage/imported/a.md'
            p.write_text('upstream error')
            with self.assertRaisesRegex(ValueError, 'no title'):
                mod.plan_promotion(root/'stage', root/'docs', ['imported/'])
            p.write_text('# Valid title\n')
            with self.assertRaisesRegex(ValueError, 'Out-of-scope'):
                mod.plan_promotion(root/'stage', root/'docs', ['archive/'])

    def test_promote_refuses_stale_or_changed_live_files(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage/archive').mkdir(parents=True)
            (root/'docs/archive').mkdir(parents=True)
            p = root/'stage/archive/a.md'
            p.write_text('# New title\nnew content\n')
            old = root/'docs/archive/a.md'
            old.write_text('# Old title\nold content\n')
            plan = mod.plan_promotion(root/'stage', root/'docs', ['archive/'])
            old.write_text('# Manual edit\n')
            self.assertTrue(hasattr(mod, 'promote'), 'guarded promotion is missing')
            with self.assertRaisesRegex(RuntimeError, 'changed during refresh'):
                mod.promote(plan, root/'stage', root/'docs')
            self.assertEqual(old.read_text(), '# Manual edit\n')

    def test_promotion_writes_new_content_and_keeps_unmentioned_pages(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage/archive').mkdir(parents=True)
            (root/'docs/archive').mkdir(parents=True)
            (root/'stage/archive/a.md').write_text('# Verified new page\nnew body\n')
            (root/'docs/archive/a.md').write_text('# Old page\nold body\n')
            (root/'docs/archive/kept.md').write_text('# Kept archive\n')
            plan = mod.plan_promotion(root/'stage', root/'docs', ['archive/'])
            mod.promote(plan, root/'stage', root/'docs')
            self.assertEqual((root/'docs/archive/a.md').read_text(), '# Verified new page\nnew body\n')
            self.assertTrue((root/'docs/archive/kept.md').exists())

    def test_summary_distinguishes_blocked_from_up_to_date(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'result_status'), 'truthful source status is missing')
        self.assertEqual(mod.result_status([], [], False), 'unchanged')
        self.assertEqual(mod.result_status([], ['HTTP 403'], False), 'blocked')
        self.assertEqual(mod.result_status([{'path': 'archive/a.md'}], [], True), 'published')
        self.assertEqual(mod.result_status([{'path': 'archive/a.md'}], ['HTTP 403'], True), 'partial')
        self.assertEqual(mod.result_status([{'path': 'archive/a.md'}], [], False), 'staged')

    def test_prepare_stage_merges_only_allowlisted_source_files(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'copy_outputs'), 'safe output selection is missing')
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            output = root/'output'
            output.mkdir()
            (output/'good.md').write_text('# Verified good page\n')
            (output/'blocked.md').write_text('# Unverified old page\n')
            mod.copy_outputs(output, root/'candidate/imported', ['good.md'])
            self.assertTrue((root/'candidate/imported/good.md').exists())
            self.assertFalse((root/'candidate/imported/blocked.md').exists())
            with self.assertRaisesRegex(ValueError, 'Invalid'):
                mod.copy_outputs(output, root/'candidate/imported', ['../good.md'])

    def test_staged_mutation_is_rejected_before_any_write(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage/archive').mkdir(parents=True)
            (root/'docs/archive').mkdir(parents=True)
            p = root/'stage/archive/a.md'
            p.write_text('# Verified page\n')
            plan = mod.plan_promotion(root/'stage', root/'docs', ['archive/'])
            p.write_text('# Changed after validation\n')
            with self.assertRaisesRegex(RuntimeError, 'Staged file changed'):
                mod.promote(plan, root/'stage', root/'docs')
            self.assertFalse((root/'docs/archive/a.md').exists())

    def test_suspicious_large_content_loss_is_not_auto_promoted(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage/imported').mkdir(parents=True)
            (root/'docs/imported').mkdir(parents=True)
            (root/'docs/imported/a.md').write_text('# Good\n' + '- [site](https://example.org/a)\n' * 200)
            (root/'stage/imported/a.md').write_text('# CAPTCHA title\nPlease verify you are human\n')
            with self.assertRaisesRegex(ValueError, 'Suspicious'):
                mod.plan_promotion(root/'stage', root/'docs', ['imported/'])

    def test_failed_publish_persists_pending_changes_for_retry(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'pending_changes'), 'failed publish retry ledger is missing')
        import json
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            ledger = root/'pending.json'
            old = [{'path': 'archive/a.md', 'sha256': 'first'}]
            ledger.write_text(json.dumps(old))
            self.assertEqual(mod.pending_changes(ledger, []), old)
            new = [{'path': 'archive/a.md', 'sha256': 'second'}]
            self.assertEqual(mod.pending_changes(ledger, new), new)

    def test_public_html_uses_utf8_and_removes_only_runtime_ui(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'article_text'), 'UTF-8 body verification is missing')
        raw = '<html><article class="md-content__inner"><h1>储物间</h1><p>上游更新</p></article></html>'.encode('utf-8')
        self.assertEqual(mod.article_text(raw), '储物间 上游更新')

    def test_exact_file_allowlist_cannot_match_similarly_prefixed_files(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            (root/'stage').mkdir()
            (root/'docs').mkdir()
            (root/'stage/proxies-index.md.extra.md').write_text('# Unintended\n')
            with self.assertRaisesRegex(ValueError, 'Out-of-scope'):
                mod.plan_promotion(root/'stage', root/'docs', ['proxies-index.md'])

    def test_named_index_suffix_is_not_a_directory_index(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(hasattr(mod, 'published_path'), 'exact index filename path mapping is missing')
        self.assertEqual(mod.published_path('proxies-index.md'), 'proxies-index/')
        self.assertEqual(mod.published_path('archive/index.md'), 'archive/')
        self.assertEqual(mod.published_path('index.md'), '')
        self.assertEqual(mod.published_path('imported/xs-skyi.md'), 'imported/xs-skyi/')

    def test_semantic_source_time_does_not_trigger_daily_rebuild(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        first='# Example\n<div class="bmk-source">抓取于 <time datetime="2026-11-05">2026-11-05</time></div>\n'
        later=first.replace('2026-11-05','2026-11-06')
        self.assertEqual(mod.semantic_content(first),mod.semantic_content(later))
        self.assertNotEqual(mod.semantic_content(first+'## 2026-11-05 release\n'),mod.semantic_content(first+'## 2026-11-06 release\n'))

    def test_formatted_and_generated_sources_compare_without_fake_update(self):
        spec = importlib.util.spec_from_file_location('sync_upstream', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root=Path(tmp);(root/'stage/imported').mkdir(parents=True);(root/'docs/imported').mkdir(parents=True)
            raw='# Author\n\n*来源：[上游](https://example.org/) · 抓取于 2026-11-05 · 去重后 1 条*\n\n- [Entry](https://example.org/a)\n'
            formatted=raw.replace('*来源：[上游](https://example.org/) · 抓取于 2026-11-05 · 去重后 1 条*','<div class="bmk-source" markdown="1">\n来源：[上游](https://example.org/) · 抓取于 2026-11-05 · 去重后 1 条\n</div>')
            (root/'stage/imported/a.md').write_text(raw)
            (root/'docs/imported/a.md').write_text(formatted)
            self.assertEqual(mod.plan_promotion(root/'stage',root/'docs',['imported/']),[])

if __name__ == '__main__':
    unittest.main()

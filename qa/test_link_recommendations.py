"""Link-only archive policy and exact historical redirects; no network fixtures."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get('BOOKMARKS_TEST_ROOT', '/srv/bookmarks/mkdocs'))


def load(name):
    path = ROOT / 'scripts' / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(module)
    return module


class LinkRecommendationTests(unittest.TestCase):
    def test_link_only_sources_never_enter_default_crawl(self):
        policy = ROOT / 'data' / 'external-sites.json'
        self.assertTrue(policy.is_file(), 'missing explicit link-only source policy')
        data = json.loads(policy.read_text())
        self.assertEqual(data['mode'], 'link_only')
        self.assertEqual(set(data['sites']), {'ausers', 'chonglangbiji', 'overoutes', 'ygpy', 'xszn', 'vpsknow'})
        self.assertTrue(all(x['mode'] == 'link_only' for x in data['sites'].values()))
        sync = load('sync_upstream')
        self.assertEqual(sync.selected_archive_sites({}), [])
        with self.assertRaisesRegex(ValueError, 'link.only|disabled'):
            sync.selected_archive_sites({'requested_sites': ['ygpy']})
        cli = subprocess.run([sys.executable, '-B', str(ROOT/'scripts/sync_upstream.py'), '--help'], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn('archive is disabled', cli.stdout)
        src = (ROOT/'scripts/sync_upstream.py').read_text()
        self.assertIn("default='imported,extra'", src)
        self.assertIn("if 'archive' in components", src)
        self.assertIn('link-only sources', src)

    def test_recommendation_page_contains_six_short_entries_and_no_embedded_content(self):
        gen = load('gen_external_sites')
        policy = gen.load_policy(ROOT/'data/external-sites.json')
        text = gen.render_index(policy)
        self.assertIn('# 资料推荐', text)
        self.assertEqual(text.count('\n- **['), 6)
        self.assertLess(len(text), 1800)
        for row in policy['sites'].values():
            self.assertIn(']('+row['url']+')', text)
        self.assertEqual(text.count('target="_blank"'), 6)
        self.assertEqual(text.count('rel="noopener"'), 6)
        tagging = load('apply_tags')
        self.assertEqual(tagging.tags_for(Path('archive/index.md')), ['储物间', '导航'])
        for forbidden in ('<style', '<script', '<iframe', 'source_url:', '抓取于', '篇正文'):
            self.assertNotIn(forbidden, text)

    def test_redirect_manifest_preserves_exact_original_and_uses_only_known_parent_for_indexes(self):
        gen = load('gen_external_sites')
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            for rel, body in {
                'index.md':'# Archive\n',
                'ygpy/index.md':'---\nsource_url: https://ygpy.net/\n---\n# Home\n',
                'ygpy/app/index.md':'---\nsource_url: https://ygpy.net/app.html\n---\n# Apps\n',
                'ygpy/app/a/index.md':'---\nsource_url: https://ygpy.net/app/a.html?lang=zh\n---\n# One\n',
                'ygpy/app/generated/index.md':'# generated category\n',
            }.items():
                target = root/rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(body)
            policy = {'mode':'link_only','sites':{'ygpy':{'mode':'link_only','url':'https://ygpy.net/','name':'YGPY','description':'简介'}}}
            manifest = gen.collect_redirects(root, policy)
            self.assertEqual(len(manifest), 4)
            self.assertEqual(manifest['/archive/ygpy/app/a/']['url'], 'https://ygpy.net/app/a.html?lang=zh')
            self.assertEqual(manifest['/archive/ygpy/app/generated/']['url'], 'https://ygpy.net/app.html')
            self.assertEqual(manifest['/archive/ygpy/app/generated/']['kind'], 'generated_index_parent')
            config = gen.render_nginx_map(manifest)
            for route in ['/archive/ygpy/app/a/', '/archive/ygpy/app/a', '/archive/ygpy/app/a/index.html']:
                self.assertIn(json.dumps(route), config)
            self.assertIn('https://ygpy.net/app/a.html?lang=zh', config)
            self.assertNotIn('https://ygpy.net/app/generated', config)
            with self.assertRaises(ValueError):
                gen.render_nginx_map({'/outside/': {'url':'javascript:alert(1)'}})

    def test_navigation_and_editorial_do_not_restore_mirror_language(self):
        nav = load('gen_archive_nav')
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp); (root/'docs/archive').mkdir(parents=True)
            (root/'docs/archive/index.md').write_text('# 资料推荐\n')
            cfg = root/'mkdocs.yml'
            cfg.write_text('nav:\n  - 资料档案:\n      - archive/index.md\n  - 关于: about.md\n')
            nav.generate(root/'docs', cfg)
            self.assertIn('  - 资料推荐:', cfg.read_text())
            self.assertNotIn('资料档案:', cfg.read_text())
            self.assertFalse(nav.generate(root/'docs', cfg))
        editorial = load('sync_editorial')
        data = {'mc':1,'mc_groups':1,'games_other':1,'proxies':1,'proxy_nav':1,'proxy_groups':1,
                'maps':1,'map_groups':1,'storage':1,'shelf':1,'translations':1,'authors':{},
                'xs':1,'rc':1,'more_sources':1,'more':1,'archive_sites':0,'archive':0,
                'recommended_sites':6,'encyclopedia':{},'rc_topics':1,'rc_offline_categories':1}
        text = editorial.about_content(data)
        self.assertIn('6 个站点', text)
        self.assertIn('不转载正文', text)
        self.assertNotIn('篇正文归档', text)
        home = editorial.home_content((ROOT/'docs/index.md').read_text(), data)
        self.assertNotIn('阅读归档', home)
        self.assertIn('](archive/)', home)
        self.assertNotIn('archive/ygpy/', home)
        self.assertNotIn('archive/xszn/', home)


if __name__ == '__main__':
    unittest.main()

"""Guard the public source edition without reading private production inputs."""
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublicSourceTests(unittest.TestCase):
    def test_private_inputs_and_internal_receipts_are_not_distributed(self):
        self.assertEqual(sorted(p.name for p in (ROOT / 'import-src').iterdir()), ['README.md'])
        for relative in [
            'data/github.json', 'data/markdown-style-headings.json',
            'data/single-upgrade-result.json', 'data/upstream-source-audit.json',
            'scripts/import-supplement-evidence.json',
            '.github/workflows/refresh-sources.yml',
        ]:
            with self.subTest(path=relative):
                self.assertFalse((ROOT / relative).exists())

    def test_imported_navigation_is_an_explicit_link_only_notice(self):
        for directory in ['imported', 'more']:
            pages = sorted((ROOT / 'docs' / directory).rglob('*.md'))
            self.assertTrue(pages)
            for page in pages:
                with self.subTest(page=page.relative_to(ROOT)):
                    text = page.read_text(encoding='utf-8')
                    self.assertIn('公开源码版的数据边界', text)
                    self.assertIn('https://nav.example.com/', text)
                    self.assertLess(len(text), 1000)
                    self.assertNotIn('解压密码', text)

    def test_public_build_has_no_private_statistics_or_deployment_step(self):
        build = (ROOT / 'build-cloud.sh').read_text()
        self.assertNotIn('python scripts/sync_editorial.py', build)
        workflow = (ROOT / '.github/workflows/cloud-build.yml').read_text()
        self.assertIn('contents: read', workflow)
        self.assertIn('test_public_source.py', workflow)
        self.assertNotIn('secrets.', workflow)
        self.assertNotIn('schedule:', workflow)
        self.assertNotIn('git push', workflow)

    def test_license_and_upstream_notices_are_present(self):
        self.assertIn('MIT License', (ROOT / 'LICENSE').read_text())
        self.assertIn('WolfeOvO', (ROOT / 'LICENSE').read_text())
        self.assertTrue((ROOT / 'NOTICE.md').is_file())
        self.assertTrue((ROOT / 'docs/assets/source-icons/LICENSE').is_file())

    def test_bundler_and_static_asset_are_still_pinned(self):
        package = json.loads((ROOT / 'package.json').read_text())
        self.assertEqual(package['devDependencies']['esbuild'], '0.25.10')
        manifest = json.loads((ROOT / 'cloud/static-assets.json').read_text())
        self.assertRegex(manifest['external_links']['sha256'], r'^[0-9a-f]{64}$')


if __name__ == '__main__':
    unittest.main()

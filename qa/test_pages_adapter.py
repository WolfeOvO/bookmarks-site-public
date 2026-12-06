"""Exercise the repository-owned Pages bundle without deploying it."""
import importlib.util
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PagesAdapterBuildTests(unittest.TestCase):
    def setUp(self):
        script = ROOT / 'scripts/build_pages_adapter.py'
        self.assertTrue(script.is_file(), 'repository-owned Pages adapter builder missing')
        spec = importlib.util.spec_from_file_location('build_pages_adapter', script)
        assert spec is not None and spec.loader is not None
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ['cloud', 'functions', 'data']:
            shutil.copytree(ROOT / name, self.root / name)
        for name in ['package.json', 'package-lock.json']:
            shutil.copy2(ROOT / name, self.root / name)
        (self.root / 'node_modules').symlink_to(ROOT / 'node_modules', target_is_directory=True)
        self.output = self.root / 'zpreview-site'
        self.output.mkdir()
        self.asset = json.loads((self.root / 'cloud/static-assets.json').read_text())['external_links']
        asset = self.output / self.asset['path'].lstrip('/')
        asset.parent.mkdir()
        asset.write_bytes((ROOT / 'docs' / self.asset['path'].lstrip('/')).read_bytes())
        self.html = '<html><head></head><body><article>原正文</article></body></html>'
        (self.output / 'index.html').write_text(self.html)

    def test_builds_advanced_worker_from_repository_files(self):
        receipt = self.module.build(self.root)
        self.assertEqual((self.output / 'index.html').read_text(), self.html)
        self.assertGreater((self.output / '_worker.js').stat().st_size, 1000)
        self.assertTrue(receipt['success'])
        self.assertIn('worker_sha256', receipt)
        self.assertEqual(receipt['static_assets'], {self.asset['path']: self.asset['sha256']})
        self.assertIn('cloud/static-assets.json', receipt['source_sha256'])
        self.assertEqual(json.loads((self.output / '_routes.json').read_text()),
                         {'version': 1, 'include': ['/*'], 'exclude': []})
        result = subprocess.run(
            ['node', '--test', str(ROOT / 'qa/pages-adapter.test.mjs')],
            env={**os.environ, 'PAGES_ADAPTER_BUNDLE': str(self.output / '_worker.js')},
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout)

    def test_rejects_new_function_routes_before_writing(self):
        (self.root / 'functions/new.js').write_text('export function onRequest() {}')
        with self.assertRaisesRegex(ValueError, 'function routes'):
            self.module.build(self.root)
        self.assertFalse((self.output / '_worker.js').exists())

    def test_rejects_missing_or_changed_static_payload(self):
        asset = self.output / self.asset['path'].lstrip('/')
        for changed in [None, b'corrupt fixture']:
            with self.subTest(changed=changed):
                if changed is None:
                    asset.unlink()
                else:
                    asset.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, 'static asset'):
                    self.module.build(self.root)
                self.assertFalse((self.output / '_worker.js').exists())

    def test_rejects_missing_adapter_source(self):
        (self.root / 'cloud/adapter/signed-request.mjs').unlink()
        with self.assertRaisesRegex(ValueError, 'adapter source'):
            self.module.build(self.root)
        self.assertFalse((self.output / '_worker.js').exists())

    def test_rejects_empty_or_legacy_html(self):
        for html in ['', self.html.replace('<head>', '<head><script src="/__ts/download/modal.js"></script>')]:
            with self.subTest(html=html):
                for name in ['_worker.js', '_routes.json']:
                    (self.output / name).unlink(missing_ok=True)
                (self.output / 'index.html').write_text(html)
                with self.assertRaises(ValueError):
                    self.module.build(self.root)
                self.assertFalse((self.output / '_worker.js').exists())

    def test_rejects_unpinned_bundler(self):
        manifest = json.loads((self.root / 'package.json').read_text())
        manifest['devDependencies']['esbuild'] = 'latest'
        (self.root / 'package.json').write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'pinned esbuild'):
            self.module.build(self.root)
        self.assertFalse((self.output / '_worker.js').exists())

    def test_rejects_receipt_symlinks_before_writing(self):
        outside = self.root / 'outside-receipt'
        outside.write_text('original fixture')
        receipts = self.root / 'build-receipts'
        receipts.mkdir()
        (receipts / 'pages-adapter.json').symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'receipt'):
            self.module.build(self.root)
        self.assertFalse((self.output / '_worker.js').exists())
        self.assertEqual(outside.read_text(), 'original fixture')

    def test_rejects_symlink_control_files_before_writing(self):
        original = 'outside-original-fixture'
        outside = self.root / 'outside'
        outside.write_text(original)
        for name in ['_worker.js', '_routes.json']:
            with self.subTest(name=name):
                for control in ['_worker.js', '_routes.json']:
                    (self.output / control).unlink(missing_ok=True)
                link = self.output / name
                link.symlink_to(outside)
                try:
                    with self.assertRaisesRegex(ValueError, 'control file'):
                        self.module.build(self.root)
                    self.assertEqual(outside.read_text(), original)
                finally:
                    link.unlink()


if __name__ == '__main__':
    unittest.main()

"""Keep only the current publication policy in a cloud-built tree."""
import importlib.util
from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ASSET = json.loads((ROOT / 'cloud/static-assets.json').read_text())['external_links']


class CloudPostbuildTests(unittest.TestCase):
    def test_preserves_native_html_without_turnstile(self):
        script = ROOT / "scripts/cloud_postbuild.py"
        self.assertTrue(script.is_file(), "missing cloud publication adapter")
        spec = importlib.util.spec_from_file_location("cloud_postbuild", script)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            tree = Path(directory)
            html = '<html lang="zh"><head></head><body><article>原正文</article></body></html>'
            (tree / "index.html").write_text(html)
            (tree / "search.json").write_text('{"items":[{"location":""}]}')
            module.process(tree)
            actual = (tree / "index.html").read_text()
            self.assertIn('<article>原正文</article>', actual)
            self.assertNotIn('/__ts/', actual)
            self.assertIn(ASSET['path'], actual)
            asset = tree / ASSET['path'].lstrip('/')
            self.assertTrue(asset.is_file())
            self.assertEqual(hashlib.sha256(asset.read_bytes()).hexdigest(), ASSET['sha256'])
            self.assertNotIn('fleet-font', actual)
            self.assertEqual((tree / 'robots.txt').read_text(), 'User-agent: *\nDisallow: /\n')
            self.assertIn('Cache-Control: public, max-age=0, must-revalidate, no-transform',
                          (tree / '_headers').read_text())
            module.process(tree)
            self.assertEqual(actual, (tree / 'index.html').read_text())

    def test_removes_legacy_gate_assets_without_changing_content(self):
        spec = importlib.util.spec_from_file_location(
            'cloud_postbuild', ROOT / 'scripts/cloud_postbuild.py')
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            tree = Path(directory)
            body = '<article><a href="https://example.com/file.zip">下载</a></article>'
            html = (
                '<html><head>'
                '<script data-cfasync="false" src="/__ts/download/modal.js?v=old"></script>'
                '<link rel="stylesheet" href="/__ts/download/modal.css?v=old">'
                '</head><body>' + body
                + '<script src="/site-assets/external-links.5e5d263a.js" defer></script></body></html>'
            )
            (tree / 'index.html').write_text(html)
            module.process(tree)
            actual = (tree / 'index.html').read_text()
            self.assertNotIn('/__ts/', actual)
            self.assertIn(body, actual)
            self.assertNotIn('external-links.5e5d263a.js', actual)
            self.assertEqual(actual.count(ASSET['path']), 1)

    def test_refuses_symlink_html_before_writing_any_output(self):
        spec = importlib.util.spec_from_file_location(
            'cloud_postbuild', ROOT / 'scripts/cloud_postbuild.py')
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree = root / 'output'
            tree.mkdir()
            outside = root / 'outside.html'
            original = '<html><head></head><body>outside fixture</body></html>'
            outside.write_text(original)
            (tree / 'index.html').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'publication HTML'):
                module.process(tree)
            self.assertEqual(outside.read_text(), original)
            self.assertFalse((tree / 'site-assets').exists())

    def test_refuses_changed_source_and_static_destination_symlink(self):
        spec = importlib.util.spec_from_file_location(
            'cloud_postbuild', ROOT / 'scripts/cloud_postbuild.py')
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree = root / 'output'
            tree.mkdir()
            (tree / 'index.html').write_text('<html><head></head><body>fixture</body></html>')
            shutil.copytree(ROOT / 'cloud', root / 'cloud')
            source = root / 'docs' / ASSET['path'].lstrip('/')
            source.parent.mkdir(parents=True)
            source.write_bytes(b'changed fixture')
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                module.process(tree, root)
            source.write_bytes((ROOT / 'docs' / ASSET['path'].lstrip('/')).read_bytes())
            outside = root / 'outside'
            outside.mkdir()
            (tree / 'site-assets').symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'destination'):
                module.process(tree, root)
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == '__main__':
    unittest.main()

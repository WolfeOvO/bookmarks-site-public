"""Zensical uses the upstream search template, Material remains untouched."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('zpreview_search_config',ROOT/'scripts/gen_zpreview_config.py')
gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)

class ZensicalSearchTests(unittest.TestCase):
 def test_preview_drops_custom_search_override_and_script(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);src=root/'mkdocs.yml';dst=root/'mkdocs.zpreview.yml'
   src.write_text('site_dir: site\nsite_url: https://example.org/\ntheme:\n  name: material\n  custom_dir: overrides\nplugins:\n  - tags\nextra_javascript:\n  - path: javascripts/search.js\n    type: module\n  - path: javascripts/ux.v1.js\nextra:\n  generator: false\n')
   original=src.read_bytes()
   with patch.object(gen,'SRC',src),patch.object(gen,'DST',dst),patch('importlib.metadata.version',return_value='0.0.74'):self.assertEqual(gen.main(),0)
   text=dst.read_text();self.assertNotIn('custom_dir: overrides',text);self.assertNotIn('javascripts/search.js',text);self.assertIn('javascripts/ux.v1.js',text);self.assertEqual(original,src.read_bytes())
 def test_styles_do_not_hide_official_search(self):
  css=(ROOT/'docs/assets/stylesheets/extra.css').read_text()
  self.assertNotRegex(css,r'(?s)\.md-search,\s*label\[for="__search"\]\s*\{\s*display:\s*none\s*!important;\s*\}')

if __name__=='__main__':unittest.main()

#!/usr/bin/env python3
import importlib.util,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent/'scripts'
spec=importlib.util.spec_from_file_location('mirrors',R/'add_gh_mirror.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class NativeMirror(unittest.TestCase):
 def test_mirror_keeps_the_real_url_but_has_no_custom_style(self):
  url='https://github.com/example/repo/releases/download/v1/file.zip'
  html,n=m.patch_html('<a href="'+url+'">下载</a>')
  self.assertEqual(n,1);self.assertIn('https://ghfast.top/'+url,html)
  self.assertNotIn('style=',html)
 def test_repeated_postbuild_does_not_duplicate_mirrors(self):
  src='<a href="https://github.com/example/repo/archive/main.zip">下载</a>'
  one,n=m.patch_html(src);two,n=m.patch_html(one)
  self.assertEqual(one,two);self.assertEqual(n,0)
if __name__=='__main__':unittest.main()

"""The theme owns the back-to-top control, without site presentation/JS mutations."""
from pathlib import Path
import os,re,subprocess,unittest
ROOT=Path(os.environ.get('NATIVE_TOP_DOCS','/srv/bookmarks/mkdocs/docs'))

class NativeTop(unittest.TestCase):
 def test_no_site_rule_targets_native_top(self):
  css=(ROOT/'assets/stylesheets/extra.css').read_text()
  css=re.sub(r'/\*.*?\*/','',css,flags=re.S)
  # Negative exclusion is allowed; no positive component/presentation rule is.
  css=css.replace(':not(.md-top)','')
  self.assertNotRegex(css,r'\.md-top\b','remove overrides rather than restyling the native control')
 def test_ripple_does_not_select_native_top(self):
  source=(ROOT/'javascripts/ux.v1.js').read_text()
  selector=re.search(r"var host = e\.target\.closest\('([^']+)'\)",source).group(1)
  self.assertNotIn('.md-top',selector,'native back-to-top must not receive ripple classes or spans')
  self.assertIn('.md-button',selector)
  self.assertIn('.dl-opts__btn',selector)
 def test_general_button_focus_explicitly_excludes_native_top(self):
  css=(ROOT/'assets/stylesheets/extra.css').read_text()
  self.assertIn('button:not(.md-top):focus-visible',css)
  self.assertNotRegex(css,r'(?<![\w-])button:focus-visible')
 def test_motion_script_still_parses(self):
  p=subprocess.run(['node','--check',str(ROOT/'javascripts/ux.v1.js')],capture_output=True,text=True)
  self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main(verbosity=2)

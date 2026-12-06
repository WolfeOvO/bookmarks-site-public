"""Restoration evidence must detect missing visible source prose, not just URLs."""
from pathlib import Path
import importlib.util,unittest
SPEC=importlib.util.spec_from_file_location('restoration_evidence',Path(__file__).with_name('check_restoration_content_build.py'))
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)

class EvidenceTests(unittest.TestCase):
    def test_missing_source_rule_is_rejected_while_source_controls_are_excluded(self):
        self.assertTrue(hasattr(M,'fragment_text_evidence'),'Final HTML evidence does not check original fragment text')
        source='<aside><h3>原始规则</h3><p>代理前后各测一次</p><div class="campaign">广告</div><button>刷新</button></aside>'
        good=M.fragment_text_evidence(source,'原始规则 代理前后各测一次')
        self.assertEqual(good['missing'],[])
        self.assertEqual(good['checked_nodes'],2)
        self.assertEqual(len(good['explicit_exclusions']),2)
        bad=M.fragment_text_evidence(source,'原始规则')
        self.assertEqual(bad['missing'],['代理前后各测一次'])
    def test_literal_url_identity_preserves_path_query_and_fragment_case(self):
        self.assertNotEqual(M.identity('https://example.test/A?q=A#B'),M.identity('https://example.test/a?q=a#b'))
        self.assertEqual(M.identity('https://EXAMPLE.test/A?q=A#B'),M.identity('https://example.test/A?q=A#B'))

if __name__=='__main__':unittest.main()

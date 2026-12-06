#!/usr/bin/env python3
"""Regression for preserving shared reading configuration on both builds."""
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]

class ReadingPipelineTests(unittest.TestCase):
    def test_native_definition_lists_enabled_in_source_config(self):
        text=(ROOT/'mkdocs.yml').read_text()
        self.assertIn('  - def_list\n',text)

    def test_both_publishers_apply_formatting_after_generation(self):
        for name in ('deploy.sh','deploy-new.sh'):
            text=(ROOT/name).read_text()
            with self.subTest(script=name):
                self.assertIn('scripts/sync_editorial.py',text)
                self.assertIn('scripts/format_reading.py',text)
                self.assertLess(text.index('scripts/gen_proxy_index.py'),text.index('scripts/format_reading.py'))
                self.assertLess(text.index('scripts/format_reading.py'),text.index('scripts/apply_tags.py'))

    def test_upstream_staging_applies_same_reading_format_before_diff(self):
        text=(ROOT/'scripts/sync_upstream.py').read_text()
        self.assertIn("root/'scripts/format_reading.py'",text)
        self.assertLess(text.index("root/'scripts/format_reading.py'"),text.index('changes = plan_promotion('))

if __name__=='__main__':
    unittest.main()

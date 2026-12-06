#!/usr/bin/env python3
"""Check that both publishing entry points serialize docs writes/builds."""
from pathlib import Path
import unittest

class BuildLockTests(unittest.TestCase):
    def test_both_deploy_entry_points_share_an_inherited_lock(self):
        root = Path(__file__).resolve().parents[1]
        for name in ['deploy.sh', 'deploy-new.sh']:
            text = (root/name).read_text()
            with self.subTest(script=name):
                self.assertIn('BOOKMARKS_BUILD_LOCK_HELD', text)
                self.assertIn('.build.lock', text)
                self.assertIn('flock -n', text)
                self.assertLess(text.index('.build.lock'), text.index('cd "$SRC"'))

    def test_both_publishers_rebuild_name_index_from_master(self):
        root = Path(__file__).resolve().parents[1]
        for name in ['deploy.sh', 'deploy-new.sh']:
            with self.subTest(script=name):
                text = (root/name).read_text()
                self.assertIn('python3 scripts/gen_proxy_index.py', text)
                self.assertLess(text.index('python3 scripts/gen_proxy_index.py'), text.index('python3 scripts/apply_tags.py'))

if __name__ == '__main__':
    unittest.main()

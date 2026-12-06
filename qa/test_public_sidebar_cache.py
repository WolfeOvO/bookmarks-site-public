"""Readbacks must request the exact current build, not a reused daily URL."""
import importlib.util
from pathlib import Path
import unittest

SPEC=importlib.util.spec_from_file_location('public_audit_cache',Path(__file__).resolve().parents[1]/'scripts/public_sidebar_audit.py')
MOD=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MOD)

class CacheTests(unittest.TestCase):
    def test_changed_html_has_a_changed_public_cache_key(self):
        self.assertTrue(hasattr(MOD,'cache_params'),'Readback still reuses a daily cache token')
        one={'html_sha256':'a'*64};two={'html_sha256':'b'*64}
        self.assertNotEqual(MOD.cache_params(one),MOD.cache_params(two))
        self.assertIn(one['html_sha256'],MOD.cache_params(one).values())

if __name__=='__main__':unittest.main()

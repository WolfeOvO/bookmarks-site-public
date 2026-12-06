#!/usr/bin/env python3
"""Only synthetic local report fixtures are used in these notification tests."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path('/home/build/.hermes/scripts/bookmarks_upstream_report.py')

class NotificationTests(unittest.TestCase):
    def module(self):
        spec = importlib.util.spec_from_file_location('upstream_report', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_new_review_candidates_are_reported_once_without_claiming_publication(self):
        mod = self.module()
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            mod.REPORT, mod.STATE = root/'report.json', root/'state.json'
            mod.REPORT.write_text(json.dumps({'status': 'unchanged', 'published': False, 'changes': [],
                'errors': [], 'review_required': [{'source': 'mcnav', 'digest': 'stable', 'novel_count': 2}]}))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                mod.main()
            self.assertIn('待核对', buf.getvalue())
            self.assertNotIn('已更新并发布', buf.getvalue())
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                mod.main()
            self.assertEqual(buf.getvalue(), '')

    def test_running_report_does_not_clear_previous_failure_state(self):
        mod = self.module()
        with tempfile.TemporaryDirectory(dir='/home/build/.hermes/cache/scratch') as tmp:
            root = Path(tmp)
            mod.REPORT, mod.STATE = root/'report.json', root/'state.json'
            mod.STATE.write_text(json.dumps({'status': 'blocked', 'digest': 'old'}))
            mod.REPORT.write_text(json.dumps({'status': 'running'}))
            mod.main()
            self.assertEqual(json.loads(mod.STATE.read_text())['status'], 'blocked')

if __name__ == '__main__':
    unittest.main()

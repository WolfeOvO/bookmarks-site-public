"""Cloud synchronization must keep the local-only coordinator safe by default."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CloudSyncTests(unittest.TestCase):
    def test_explicit_cloud_source_only_mode_is_available(self):
        result = subprocess.run([sys.executable, str(ROOT/'scripts/sync_upstream.py'), '--help'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--cloud', result.stdout)
        self.assertIn('--source-only', result.stdout)


if __name__ == '__main__':
    unittest.main()

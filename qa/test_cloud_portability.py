"""The cloud checkout must not need another server's filesystem."""
from pathlib import Path
import importlib.util
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    spec = importlib.util.spec_from_file_location(Path(relative).stem, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CloudPortabilityTests(unittest.TestCase):
    def test_catalog_consumers_use_repository_owned_input(self):
        expected = ROOT / "data/proxy_catalog.json"
        self.assertTrue(expected.is_file())
        consumers = {
            "hooks/catalog.py": "CATALOG_FILE",
            "scripts/gen_proxy_native.py": "DATA",
            "scripts/gen_proxy_index.py": "DEFAULT_CATALOG",
            "scripts/gen_detail_nav.py": "CATALOG",
            "scripts/sync_editorial.py": "MASTER",
        }
        for relative, attribute in consumers.items():
            with self.subTest(consumer=relative):
                self.assertEqual(getattr(load(relative), attribute), expected)

    def test_link_checker_default_is_checkout_docs(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'scripts/check_links.py')],
                cwd=directory, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(str(ROOT / 'docs'), result.stdout)


if __name__ == "__main__":
    unittest.main()

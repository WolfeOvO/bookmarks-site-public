#!/usr/bin/env python3
"""Tests for the shared native reading layer, before DOM acceptance."""
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ReadingStylesTests(unittest.TestCase):
    def test_shared_reading_layer_has_semantic_roles_without_font_replacement(self):
        text=(ROOT/'docs/assets/stylesheets/extra.css').read_text()
        self.assertIn('/* reading.v1', text, 'shared reading styles are missing')
        reading=text.split('/* reading.v1',1)[1]
        for role in ['.bmk-source', '.bmk-entry-meta', '.md-typeset dt', '.md-typeset blockquote', '.md-typeset h2', '.md-typeset h3']:
            with self.subTest(role=role): self.assertIn(role,reading)
        self.assertNotIn('font-family:',reading)
        self.assertNotIn('@font-face',reading)
        self.assertNotIn('display: none',reading)
        self.assertIn('min-height: 2.2rem',reading)  # Explicit TOC touch target only.
        self.assertNotRegex(reading, r'details\s*>\s*summary\s*\{[^}]*min-height')
        self.assertIn('prefers-reduced-motion',reading)

if __name__=='__main__':
    unittest.main()

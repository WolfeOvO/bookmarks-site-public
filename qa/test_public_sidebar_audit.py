"""Public semantic sidebar audit regression fixtures."""
from pathlib import Path
import importlib.util
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'scripts/public_sidebar_audit.py'


class PublicAuditTests(unittest.TestCase):
    def test_sidebar_toc_footer_and_body_changes_cannot_be_hidden_by_status200(self):
        self.assertTrue(SCRIPT.exists(),'full public sidebar comparison missing')
        spec=importlib.util.spec_from_file_location('sidebar_audit',SCRIPT);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        page='''<html><aside class="md-sidebar--primary"><nav><ul><li><a href="../">Parent</a><nav><a href="./" class="md-nav__link--active">Current</a><a href="../sibling/">Sibling</a></nav></li></ul></nav></aside><aside class="md-sidebar--secondary"><a href="#part">Part</a></aside><article class="md-content__inner"><h1 id="title">Title</h1><h2 id="part">Part</h2><p>Original body</p></article><footer><nav class="md-footer__inner"><a class="md-footer__link--prev" aria-label="上一页: Parent" href="../">Parent</a><a class="md-footer__link--next" aria-label="下一页: Sibling" href="../sibling/">Sibling</a></nav></footer></html>'''
        base='https://docs.example.com/bookmarks/archive/xszn/software/system/'
        expected=m.signature(page,base)
        self.assertEqual(m.compare(expected,m.signature(page,base)),[])
        mutations=[('../sibling/','../wrong/','primary'),('class="md-nav__link--active"','','primary'),('href="#part"','href="#missing"','toc'),('md-footer__link--prev','md-footer__link--next','footer'),('Original body','Missing body','body')]
        for old,new,section in mutations:
            with self.subTest(section=section):
                bad=m.signature(page.replace(old,new),base)
                self.assertIn(section,m.compare(expected,bad))

    def test_output_mapping_keeps_named_index_and_build_scope(self):
        self.assertTrue(SCRIPT.exists(),'full public sidebar comparison missing')
        spec=importlib.util.spec_from_file_location('sidebar_audit',SCRIPT);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.route('archive/x/index.md'),'archive/x/')
        self.assertEqual(m.route('proxies-index.md'),'proxies-index/')
        self.assertEqual(m.route('index.md'),'')


if __name__=='__main__':unittest.main()

"""Regression for the sidebar acceptance seam, including former false passes."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().with_name('check_navigation_build.py')
spec=importlib.util.spec_from_file_location('nav_acceptance',SCRIPT)
nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)


class AcceptanceTests(unittest.TestCase):
    def test_nested_nav_parser_keeps_full_sidebar_not_first_closed_nav(self):
        f=nav.NavFacts()
        f.feed('<aside class="md-sidebar md-sidebar--primary"><nav><a href="../">parent</a><nav><a class="md-nav__link--active" href="./">current</a></nav><a href="../sibling/">sibling</a></nav></aside><aside class="md-sidebar--secondary"><a href="#heading">toc</a></aside>')
        self.assertEqual(f.links,['../','./','../sibling/'])
        self.assertEqual(f.active,['./'])
        self.assertEqual(f.primary,0)

    def test_sparse_sidebar_without_current_page_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree=Path(tmp);p=tree/'archive/xszn/software/system/index.html';p.parent.mkdir(parents=True)
            p.write_text('<aside class="md-sidebar--primary"><a href="../../">行书指南</a></aside>')
            result=nav.verify(tree,[{'系统':'archive/xszn/software/system/index.md'}])
            self.assertTrue(any(x['error']=='no active current page' for x in result['failures']))

    def test_valid_context_and_current_link_pass_but_missing_sibling_fails(self):
        tree_nav=[{'分类':['archive/index.md',{'One':'archive/one/index.md'},{'Two':'archive/two/index.md'}]}]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for route in ['archive','archive/one','archive/two']:
                p=root/route/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
                base='/' + route+'/'
                from urllib.parse import urljoin
                links=''.join('<a '+('class="md-nav__link--active"' if target==base else '')+' href="'+target+'">n</a>' for target in ['/archive/','/archive/one/','/archive/two/'])
                order=['/archive/','/archive/one/','/archive/two/'];index=order.index(base)
                footer=('' if index==0 else '<a class="md-footer__link--prev" href="'+order[index-1]+'">Prev</a>')+('' if index==len(order)-1 else '<a class="md-footer__link--next" href="'+order[index+1]+'">Next</a>')
                p.write_text('<aside class="md-sidebar--primary">'+links+'</aside><article class="md-content__inner"><h1>Content</h1></article><footer>'+footer+'</footer>')
            self.assertFalse(nav.verify(root,tree_nav)['failures'])
            p=root/'archive/one/index.html';p.write_text(p.read_text().replace('<a  href="/archive/two/">n</a>',''))
            self.assertTrue(any(x['error']=='missing context links' for x in nav.verify(root,tree_nav)['failures']))


if __name__=='__main__':unittest.main()

"""Navigation regression gates must reject each previously missed defect."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
SCRIPT=Path(__file__).with_name('check_navigation_build.py')
spec=importlib.util.spec_from_file_location('nav_complete',SCRIPT);nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)


class CompleteNavTests(unittest.TestCase):
    def fixture(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);r=Path(tmp.name)
        tree=[{'A':'a.md'},{'B':'b.md'}]
        for page in ['a','b']:
            p=r/page/'index.html';p.parent.mkdir(parents=True)
            links='<a href="/a/"'+(' class="md-nav__link--active"' if page=='a' else '')+'>A</a><a href="/b/"'+(' class="md-nav__link--active"' if page=='b' else '')+'>B</a>'
            footer='<a class="md-footer__link--next" href="/b/">B</a>' if page=='a' else '<a class="md-footer__link--prev" href="/a/">A</a>'
            p.write_text('<div class="md-sidebar--primary">'+links+'</div><div class="md-sidebar--secondary"><a href="#part">Part</a></div><article class="md-content__inner"><h1 id="title">Title</h1><h2 id="part">Part</h2></article><footer>'+footer+'</footer>')
        return r,tree
    def test_original_complete_fixture_passes(self):
        root,tree=self.fixture();self.assertFalse(nav.verify(root,tree)['failures'])
    def test_four_single_faults_are_rejected(self):
        for old,new,kind in [('<a href="#part">Part</a>','','toc'),('md-footer__link--next" href="/b/"','md-footer__link--next" href="/a/"','footer'),('>A</a>','></a>','blank'),('</div><div class="md-sidebar--secondary">','<a href="/missing/">Bad</a></div><div class="md-sidebar--secondary">','target')]:
            with self.subTest(kind=kind):
                root,tree=self.fixture();p=root/'a/index.html';p.write_text(p.read_text().replace(old,new,1));self.assertTrue(nav.verify(root,tree)['failures'],'Missed '+kind)


if __name__=='__main__':unittest.main()

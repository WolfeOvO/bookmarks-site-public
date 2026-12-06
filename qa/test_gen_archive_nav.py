"""Generated archive navigation must cover the actual page tree."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import json

SCRIPT=Path(__file__).resolve().parents[1]/'scripts/gen_archive_nav.py'


def load():
    spec=importlib.util.spec_from_file_location('archive_nav',SCRIPT)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


def paths(nodes):
    out=[]
    for item in nodes:
        if isinstance(item,str):out.append(item)
        else:
            for val in item.values():
                out.extend(paths(val) if isinstance(val,list) else [val])
    return out


class ArchiveNavTests(unittest.TestCase):
    def test_all_existing_archive_pages_are_in_explicit_navigation(self):
        self.assertTrue(SCRIPT.exists(),'archive navigation generator missing')
        mod=load()
        docs=SCRIPT.parents[1]/'docs'
        nodes=mod.archive_tree(docs)
        actual=paths(nodes)
        expected=sorted(p.relative_to(docs).as_posix() for p in (docs/'archive').rglob('*.md'))
        self.assertEqual(sorted(actual),expected)
        self.assertEqual(len(actual),len(set(actual)))
        self.assertEqual(actual, ['archive/index.md'])

    def test_section_indexes_and_new_source_pages_appear_without_manual_config_edits(self):
        self.assertTrue(SCRIPT.exists(),'archive navigation generator missing')
        mod=load()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);docs=root/'docs'
            for path,title in [('index.md','资料档案'),('demo/index.md','原站'),('demo/group/index.md','分类'),('demo/group/page/index.md','文章')]:
                p=docs/'archive'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('---\ntitle: '+json.dumps(title,ensure_ascii=False)+'\n---\n# '+title+'\n')
            tree=mod.archive_tree(docs)
            self.assertEqual(paths(tree),['archive/index.md','archive/demo/index.md','archive/demo/group/index.md','archive/demo/group/page/index.md'])
            self.assertEqual(tree[1]['原站'][0],'archive/demo/index.md')
            self.assertEqual(tree[1]['原站'][1]['分类'][0],'archive/demo/group/index.md')
            cfg=root/'mkdocs.yml';cfg.write_text('nav:\n  - 首页: index.md\n  - 资料档案:\n      - archive/index.md\n  - 关于: about.md\n')
            self.assertTrue(mod.generate(docs,cfg))
            before=cfg.read_bytes();self.assertFalse(mod.generate(docs,cfg));self.assertEqual(cfg.read_bytes(),before)
            p=docs/'archive/demo/group/new/index.md';p.parent.mkdir();p.write_text('---\ntitle: New\n---\n# New\n')
            self.assertTrue(mod.generate(docs,cfg));self.assertIn('archive/demo/group/new/index.md',cfg.read_text())
            self.assertIn('  - 关于: about.md',cfg.read_text())


if __name__=='__main__':unittest.main()

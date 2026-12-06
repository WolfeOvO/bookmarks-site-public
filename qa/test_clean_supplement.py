import importlib.util
from pathlib import Path
from unittest.mock import patch
import unittest,sys
MODULE=Path(sys.argv.pop(1)) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else Path(__file__).resolve().parent.parent/'scripts/import_supplement.py'
spec=importlib.util.spec_from_file_location('supplement_under_test',MODULE)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class CleanSupplement(unittest.TestCase):
 def fixture(self):
  return [{'title':'副业','source':'/private/raw/pages_xiaojiwo.json','sourceurl':'https://xiaoshuai.site/xiaojiwo/bookmark_1756109343375_12270','raw_selector':'html:nth-of-type(1) > body','sha256':'ab','categories':[('x','已有分类'),('y','新分类'),('z','新分类')],'blocks':[{'text':'补回的原文说明','markdown':'补回的原文说明','selector':'p'}],'entries':[{'title':'新链接','url':'https://example.org/?x=1&y=2#keep','kind':'link'},{'title':'新链接','url':'https://example.org/?x=1&y=2#keep','kind':'link'}]}]
 def render(self,body='# 标题\n\n## 已有分类\n\n- [已有](https://existing.example/)\n'):
  with patch.object(m,'sources',return_value=self.fixture()):return body,m.supplement('imported/xs-test.md',body,Path('.'))
 def test_audit_metadata_never_becomes_public_body_or_toc(self):
  old,new=self.render()
  for bad in ['原来源遗漏补充','原始索引','缓存文件','pages_xiaojiwo.json','nth-of-type','### 来源','原来源分类目录']:
   self.assertNotIn(bad,new)
  self.assertTrue(new.startswith(old));self.assertIn('补回的原文说明',new)
 def test_no_duplicate_categories_or_links(self):
  old,new=self.render();added=new[len(old):]
  self.assertNotIn('- 已有分类',added);self.assertEqual(added.count('- 新分类'),1)
  self.assertEqual(added.count('https://example.org/?x=1&y=2#keep'),1)
 def test_idempotent_owned_output(self):
  old,new=self.render()
  with patch.object(m,'sources',return_value=self.fixture()):again=m.supplement('imported/xs-test.md',new,Path('.'))
  self.assertEqual(new,again)
 def test_original_links_and_source_provenance_preserved(self):
  old,new=self.render()
  for u in ['https://existing.example/','https://example.org/?x=1&y=2#keep','https://xiaoshuai.site/xiaojiwo/bookmark_1756109343375_12270']:
   self.assertIn(u,new)
if __name__=='__main__':unittest.main()

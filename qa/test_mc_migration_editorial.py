import unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from mc_content_policy import apply_mc_policy
import sync_editorial

class EditorialTests(unittest.TestCase):
 def test_refresh_cannot_restore_mc(self):
  old='---\ntitle: test\n---\n\n*来源 · 去重后 2 条*\n\n- [在线 CS](https://krunker.io/) — [我的世界](https://classic.minecraft.net/)\n'
  new,rows=apply_mc_policy(old,'imported/rc-list.md',{})
  self.assertNotIn('classic.minecraft.net',new)
  self.assertEqual(apply_mc_policy(new,'imported/rc-list.md',{})[0],new)
  self.assertIn('去重后 1 条',new)
 def test_home_has_only_mc_repository_entry(self):
  text=(ROOT/'docs/index.md').read_text()
  d=sync_editorial.collect_counts(sync_editorial.Sources(ROOT/'docs'))
  new=sync_editorial.home_content(text,d)
  self.assertIn('https://mc.example.com/',new)
  self.assertNotIn('](games/)',new)
  self.assertNotIn('https://games.example.com/',new)
if __name__=='__main__':unittest.main()

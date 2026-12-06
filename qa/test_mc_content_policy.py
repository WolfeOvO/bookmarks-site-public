import unittest
import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class PolicyTests(unittest.TestCase):
 def module(self):
  p=ROOT/'scripts/mc_content_policy.py'
  self.assertTrue(p.exists(),'MC public content policy is missing')
  s=importlib.util.spec_from_file_location('mc_policy_test',p);assert s and s.loader
  m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 def test_only_mc_inline_fragment_is_removed(self):
  m=self.module();old='- [在线 CS](<https://krunker.io/?game=SV:umt2g>) — [我的世界](<https://classic.minecraft.net/?join=XeFyaTfaMDn-1-Px>)\n'
  text,rows=m.apply_mc_policy(old,'imported/rc-list.md',{})
  self.assertEqual(text,'- [在线 CS](<https://krunker.io/?game=SV:umt2g>)\n')
  self.assertEqual(rows[0]['original_url'],'https://classic.minecraft.net/?join=XeFyaTfaMDn-1-Px')
 def test_curated_wiki_translation_block_moved(self):
  m=self.module();old='- **[Minecraft Wiki](https://en.minecraft.wiki/)** — wiki\n    - 译本：[中文](https://zh.minecraft.wiki/)\n- [Terraria](https://terraria.wiki.gg/)\n'
  text,rows=m.apply_mc_policy(old,'gaming.md',{})
  self.assertEqual(text,'- [Terraria](https://terraria.wiki.gg/)\n');self.assertEqual(len(rows),2)
 def test_audio_mc_and_multigame_curseforge_preserved(self):
  m=self.module();old='- [ncm／mc／tkm 转码](https://flowus.cn/x)\n- [CurseForge](https://www.curseforge.com/)\n'
  self.assertEqual(m.apply_mc_policy(old,'more/a.md',{})[0],old)
 def test_policy_skips_fenced_code_and_raw_archives(self):
  m=self.module();old='```\n- [Minecraft](https://minecraft.net)\n```\n'
  self.assertEqual(m.apply_mc_policy(old,'more/a.md',{})[0],old)
  self.assertEqual(m.apply_mc_policy(old,'import-src/raw.html',{})[0],old)
 def test_known_mc_sources_do_not_return_after_refresh(self):
  import json
  m=self.module();policy=json.loads((ROOT/'data/mc-content-policy.json').read_text())
  urls=['https://www.mcmod.cn','https://fabricmc.net','https://www.curseforge.com/minecraft/mc-mods/example']
  old=''.join('- [MC source]('+url+')\n' for url in urls)+'- [CurseForge](https://www.curseforge.com/)\n- [audio mc](https://flowus.cn/audio)\n'
  new,rows=m.apply_mc_policy(old,'imported/refreshed.md',policy)
  self.assertEqual(len(rows),3)
  self.assertEqual(new,'- [CurseForge](https://www.curseforge.com/)\n- [audio mc](https://flowus.cn/audio)\n')
if __name__=='__main__':unittest.main()

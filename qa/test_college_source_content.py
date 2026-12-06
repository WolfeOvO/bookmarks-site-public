"""College source tables and categories are content, even without links."""
from pathlib import Path
import importlib.util,tempfile,unittest,shutil
ROOT=Path(__file__).resolve().parents[1]


class CollegeTests(unittest.TestCase):
    def test_real_college_has_all_subjects_tables_and_fourth_column_link(self):
        spec=importlib.util.spec_from_file_location('college_importer',ROOT/'scripts/import_external.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            m.generate(ROOT/'import-src',out,'2026-11-06',outputs=['rc-college.md'])
            text=(out/'rc-college.md').read_text()
            self.assertIn('https://mp.weixin.qq.com/s/YTZUaIUGz_DzVYCT0UhuEQ',text)
            self.assertIn('000-总类',text);self.assertIn('900-历史地理',text)
            self.assertIn('哲学自学指南',text);self.assertIn('更新中....',text)
            self.assertNotIn('没有可收录',text);self.assertNotIn('作者暂未更新',text)


if __name__=='__main__':unittest.main()

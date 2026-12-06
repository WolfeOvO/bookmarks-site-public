"""Regression tests for the site's explicit FEX + Chinese copywriting policy."""
import importlib.util
from pathlib import Path
import unittest
P=Path(__file__).resolve().parents[1]/'scripts/markdown_style.py'
def normalize(text, **kwargs):
    if not P.exists():
        return text  # Missing implementation must fail on the observed output.
    spec=importlib.util.spec_from_file_location('tested_markdown_style', P)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.normalize_text(text, **kwargs)
class MarkdownStyleTests(unittest.TestCase):
    def test_plain_cjk_ascii_and_unit_spacing(self):
        self.assertEqual(normalize('使用GitHub获取10GB文件，提升15%，角度90°。\n'),
                         '使用 GitHub 获取 10 GB 文件，提升 15%，角度 90°。\n')
    def test_technical_payload_is_immutable(self):
        raw='''---
title: GitHub配置
tags: [项目ID]
---

配置`中文Key=值`后使用[GitHub链接](https://example.test/中文(a)?q=项目ID#中文ID)。

```sh
printf "中文Hello"; curl 'https://example.test/?q=中文'
```

<div class="中文class" data-id="中文ID">测试HTML内容</div>

<script type="application/json">{"name":"中文Hello"}</script>

!!! info "GitHub配置"
    保留10GB文件。

=== "Windows下载"
    运行`中文Command`即可。

请保留文件my_file-1.2.exe、版本1.20.30.02及仓库Owner/Repo_Name。
'''
        expected='''---
title: GitHub配置
tags: [项目ID]
---

配置 `中文Key=值` 后使用 [GitHub 链接](https://example.test/中文(a)?q=项目ID#中文ID)。

```sh
printf "中文Hello"; curl 'https://example.test/?q=中文'
```

<div class="中文class" data-id="中文ID">测试 HTML 内容</div>

<script type="application/json">{"name":"中文Hello"}</script>

!!! info "GitHub 配置"
    保留 10 GB 文件。

=== "Windows 下载"
    运行 `中文Command` 即可。

请保留文件 my_file-1.2.exe、版本 1.20.30.02 及仓库 Owner/Repo_Name。
'''
        self.assertEqual(normalize(raw), expected)
        self.assertEqual(normalize(expected), expected)
    def test_punctuation_case_and_official_names(self):
        raw='推荐Github, 配置完成! 不要重复标点！！英文原句「Stay hungry, stay foolish.」保持。\n豆瓣FM与QQ音乐提供15 %提升，容量20TB。\n'
        expected='推荐 GitHub，配置完成！不要重复标点！英文原句「Stay hungry, stay foolish.」保持。\n豆瓣FM 与 QQ音乐 提供 15% 提升，容量 20 TB。\n'
        self.assertEqual(normalize(raw),expected)
        self.assertEqual(normalize(expected),expected)
    def test_heading_structure_and_legacy_anchors(self):
        raw='# 文档标题 {#title-old}\n正文。\n##GitHub配置 ##\n段落。\n### 子章节\n内容。\n'
        expected='文档标题 {#title-old}\n==========================\n\n正文。\n\n## GitHub 配置 {#github-old}\n\n段落。\n\n### 子章节\n\n内容。\n'
        self.assertEqual(normalize(raw,heading_ids=[{'level':2,'text':'GitHub配置','id':'github-old'}]),expected)
        self.assertEqual(normalize(expected),expected)
    def test_chinese_punctuation_preserves_markdown_indentation(self):
        raw='!!! note "说明"\n    （中文）\n\n- **项目**：链接。\n'
        self.assertEqual(normalize(raw),raw)
    def test_multiline_raw_code_and_reference_targets(self):
        raw='''[项目ID]: https://example.test/中文ID "中文Hello"

<div data-id="中文ID"
 class="配置Class">中文HTML</div>

~~~json
{"key":"中文Hello"}
~~~
'''
        self.assertEqual(normalize(raw),raw.replace('中文HTML','中文 HTML'))
    def test_title_reader(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('tested_markdown_style',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.title_text('# 文档标题 {#old}\n\n正文'),'文档标题')
        self.assertEqual(m.title_text('文档标题 {#old}\n==========================\n\n正文'),'文档标题')
    def test_structure_does_not_invent_heading_from_list_or_fragment(self):
        raw='- #tag 中文标签\n\n#1234 记录编号\n\n### 章节 ###\n\n内容。\n'
        expected='- #tag 中文标签\n\n#1234 记录编号\n\n### 章节\n\n内容。\n'
        self.assertEqual(normalize(raw),expected)
    def test_ascii_component_quotes_and_curly_quotes(self):
        raw='???+ info "GitHub配置"\n    使用“简体中文”和‘备用’方案。\n'
        self.assertEqual(normalize(raw),'???+ info "GitHub 配置"\n    使用「简体中文」和『备用』方案。\n')
    def test_link_title_quotes_are_immutable(self):
        raw='[功能示例](https://example.test/img.png "功能示例")\n'
        self.assertEqual(normalize(raw),raw)
    def test_multiple_ascii_quotes_remain_balanced(self):
        raw='点击"Profile"，再点击"Download"下载。\n'
        expected='点击「Profile」，再点击「Download」下载。\n'
        self.assertEqual(normalize(raw),expected)
        self.assertEqual(normalize(expected),expected)
    def test_indented_code_is_fenced_not_rewritten(self):
        raw='说明。\n\n    echo "中文Hello"\n    export 项目ID=abc\n\n后文。\n'
        expected='说明。\n\n```text\necho "中文Hello"\nexport 项目ID=abc\n```\n\n后文。\n'
        self.assertEqual(normalize(raw),expected)
    def test_nested_lists_and_component_body_are_not_code(self):
        raw='- 项目\n\n    - 使用GitHub\n\n!!! note "说明"\n\n    使用GitHub。\n'
        self.assertEqual(normalize(raw),raw.replace('使用GitHub','使用 GitHub'))
    def test_reviewed_reference_and_image_syntax(self):
        raw='使用[项目ID]与[^脚注ID]；说明![截图](image.png)。\n\n[项目ID]: /target/中文ID "标题"\n[^脚注ID]: 使用GitHub。\n'
        expected='使用[项目ID]与[^脚注ID]；说明![截图](image.png)。\n\n[项目ID]: /target/中文ID "标题"\n[^脚注ID]: 使用 GitHub。\n'
        self.assertEqual(normalize(raw),expected)
    def test_reviewed_inline_code_spans_and_fence_indentation(self):
        raw='说明`中文Hello\n项目ID`。\n\n ```text\n中文Hello\n  ````\n\n> ```text\n> 中文Hello\n> ````\n\n段落GitHub。\n'
        expected=raw.replace('说明`','说明 `').replace('段落GitHub','段落 GitHub')
        self.assertEqual(normalize(raw),expected)
    def test_reviewed_entity_and_nested_link_heading_keys(self):
        raw='## 中文ID &amp; [配置](a(b))\n\n正文。\n'
        headings=[{'level':2,'text':'中文ID & 配置','id':'legacy'}]
        self.assertEqual(normalize(raw,heading_ids=headings),'## 中文 ID &amp; [配置](a(b)) {#legacy}\n\n正文。\n')
    def test_chinese_copy_inside_corner_quotes_gets_spacing(self):
        self.assertEqual(normalize('选择「GitHub配置」继续。\n'),'选择「GitHub 配置」继续。\n')
    def test_fullwidth_numbers_units_and_chinese_parentheses(self):
        raw='带宽10Gbps，容量20TB；处理(中文内容)后完成。\n使用 A/B 两种方案。\n'
        self.assertEqual(normalize(raw),'带宽 10 Gbps，容量 20 TB；处理（中文内容）后完成。\n使用 A/B 两种方案。\n')
    def test_strip_document_title_supports_both_styles(self):
        spec=importlib.util.spec_from_file_location('tested_markdown_style',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.strip_document_title('# 标题\n\n## 章节\n正文'),'\n## 章节\n正文')
        self.assertEqual(m.strip_document_title('标题 {#old}\n==========================\n\n## 章节\n正文'),'\n## 章节\n正文')
    def test_component_html_title_keeps_parent_token_scope(self):
        raw='=== "<img class=\'tab-logo\' src=\'/gamelib/img/logos/x.svg\' alt=\'\'> Windows下载"\n\n    内容GitHub。\n'
        self.assertEqual(normalize(raw),raw.replace('Windows下载','Windows 下载').replace('内容GitHub','内容 GitHub'))
    def test_nested_parentheses_and_new_punctuation_are_idempotent(self):
        raw='支持(中文(内部说明))。中文. English sentence.\n'
        out=normalize(raw)
        self.assertEqual(out,'支持（中文（内部说明））。中文。English sentence.\n')
        self.assertEqual(normalize(out),out)
    def test_inline_prose_command_is_immutable(self):
        raw='命令行 python3 -c \'import urllib.parse; print(urllib.parse.quote("你的链接"))\'。\n'
        self.assertEqual(normalize(raw),raw)
    def test_bare_url_and_filename_boundaries_do_not_shift_on_second_pass(self):
        raw='服务 https://dns.nextdns.io/your-id (NextDNS)，以及KeyChanger.uc.js热键命令。\n'
        out=normalize(raw)
        self.assertEqual(out,'服务 https://dns.nextdns.io/your-id (NextDNS)，以及 KeyChanger.uc.js 热键命令。\n')
        self.assertEqual(normalize(out),out)
    def test_heading_attributes_survive_cjk_punctuation(self):
        raw='## 版本更新内容（Minecraft Wiki）\n\n正文。\n'
        expected='## 版本更新内容（Minecraft Wiki） {#minecraft-wiki}\n\n正文。\n'
        self.assertEqual(normalize(raw,heading_ids=[{'level':2,'text':'版本更新内容（Minecraft Wiki）','id':'minecraft-wiki'}]),expected)
        self.assertEqual(normalize(expected),expected)
        raw='## 升级与覆盖安装 {: #upgrade }\n\n正文。\n'
        self.assertEqual(normalize(raw,heading_ids=[{'level':2,'text':'升级与覆盖安装','id':'upgrade'}]),raw)
    def test_list_syntax_space_before_chinese_quotes_is_preserved(self):
        raw='- 「皮肤」按钮。\n    - 现在为主菜单上的图标。\n- 「item」字段。\n    - minecraft:crafting_shaped\n'
        self.assertEqual(normalize(raw),raw)
        self.assertEqual(normalize(normalize(raw)),raw)
        raw='> 「引用」正文。\n\n1. 「步骤」正文。\n'
        self.assertEqual(normalize(raw),raw)
    def test_legacy_nested_heading_preserves_id(self):
        raw='- 标签改名\n    - #on_trial_explorer_maps → #on_buried_trial_chambers_maps更新日志。\n'
        h=[{'level':1,'id':'legacy-nested','text':'on_trial_explorer_maps → #on_buried_trial_chambers_maps更新日志。'}]
        out=normalize(raw,heading_ids=h)
        self.assertIn('{#legacy-nested}',out)
        self.assertEqual(normalize(out,heading_ids=h),out)
    def test_heading_css_and_id_share_one_attribute_list(self):
        raw='### 版本 { .ore-version-heading }\n\n正文。\n'
        headings=[{'level':3,'text':'版本','id':'version-old'}]
        expected='### 版本 { .ore-version-heading #version-old }\n\n正文。\n'
        self.assertEqual(normalize(raw,heading_ids=headings),expected)
        self.assertEqual(normalize(expected,heading_ids=headings),expected)
    def test_broken_inline_marker_does_not_consume_next_paragraph(self):
        raw='不完整的``示例\n\n正文`scoreboard teams add "@e"`继续。\n\n正文`title ... clear`继续。\n'
        out=normalize(raw)
        self.assertIn('`scoreboard teams add "@e"`',out)
        self.assertIn('`title ... clear`',out)
    def test_embedded_json_is_immutable(self):
        raw='设置：{"biome_source":{"type":"minecraft:checkerboard"}}。\n'
        self.assertEqual(normalize(raw),raw)
    def test_unclosed_table_row_code_does_not_change_later_command(self):
        raw='| 说明 | 命令 |\n| --- | --- |\n| 第一条 | `opkg list-installed |\n| 第二条 | `logread -e passwall` |\n| 检查 | `grep -R "rule_set|geosite|geoip" /tmp /var 2>/dev/null` |\n'
        self.assertEqual(normalize(raw),raw)
    def test_emoji_shortcodes_are_syntax_not_punctuation(self):
        raw='- [项目：:art: 一款基于WordPress的主题。](https://example.test/)\n'
        self.assertEqual(normalize(raw),raw.replace('基于WordPress的','基于 WordPress 的'))
if __name__=='__main__':unittest.main(verbosity=2)

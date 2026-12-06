#!/usr/bin/env python3
"""从共用 mkdocs.yml 派生正式单站 Zensical 配置。

文件名沿用 mkdocs.zpreview.yml 以兼容工具，不再发布公开预览。
保留共用 Markdown/nav/hooks 与解析依赖，使用官方搜索。
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "mkdocs.yml"
DST = ROOT / "mkdocs.zpreview.yml"
NEW_SITE_URL = "https://nav.example.com/"

HEADER = (
    "# Zensical 正式单站构建（nav.example.com）\n"
    "# ⚠️ 本文件由 scripts/gen_zpreview_config.py 从 mkdocs.yml 自动生成，不要手改。\n"
)

ZP_PLUGINS = [
    "plugins:",
    "  - tags:",
    "      tags_file: tags.md",
]


def plugins_for(version: str) -> list[str]:
    numbers = tuple(int(x) for x in re.findall(r'\d+', version)[:3])
    return ['plugins:', '  - tags'] if numbers >= (0, 1, 0) else list(ZP_PLUGINS)


def main() -> int:
    from importlib.metadata import version
    plugins = plugins_for(version('zensical'))
    lines = SRC.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    hits = {"site_dir": 0, "site_url": 0, "plugins": 0}
    skipping_plugin = False
    skipping_search_js = False

    for line in lines:
        if skipping_plugin:
            if line.startswith(("  ", "\t")) or not line.strip():
                continue
            skipping_plugin = False
        if skipping_search_js:
            if line.startswith("  - path:"):
                skipping_search_js = False
            else:
                continue

        if re.match(r"^site_dir:", line):
            out.append("site_dir: zpreview-site")
            hits["site_dir"] += 1
        elif re.match(r"^site_url:", line):
            out.append(f"site_url: !ENV [SITE_URL, '{NEW_SITE_URL}']")
            hits["site_url"] += 1
        elif re.match(r"^plugins:", line):
            out.extend(plugins)
            hits["plugins"] += 1
            skipping_plugin = True
        elif re.match(r"^  custom_dir:\s*overrides\s*$", line):
            # overrides 当前只有自研 search.html；新版直接使用上游原生模板。
            continue
        elif line.strip() == "- path: javascripts/search.js":
            skipping_search_js = True
        else:
            out.append(line)

    for key in ("site_dir", "site_url", "plugins"):
        if hits[key] != 1:
            print(f"mkdocs.yml 里 {key} 出现次数异常：{hits[key]}", file=sys.stderr)
            return 1

    for i, line in enumerate(out):
        if line.rstrip() == "extra:":
            out.insert(i + 1, "  no_custom_search: true")
            break
    else:
        out.extend(["extra:", "  no_custom_search: true"])

    DST.write_text(HEADER + "\n".join(out) + "\n", encoding="utf-8")
    print(f"mkdocs.zpreview.yml 已生成：{len(out)} 行（按 Zensical {version('zensical')} 生成标签配置）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""给 docs 下每个 Markdown 页面补 tags 前置元数据（Zensical 新版标签/筛选用）。

储物间的页面全部已有 front matter（title/description），这里只往里追加 tags；
幂等：已有 tags 的页面跳过。主站（MkDocs + plugins: []）不启用 tags 插件，字段不影响旧版。

用法：python3 scripts/apply_tags.py [--dry-run]
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

SECTION = {
    "proxies": "代理",
    "proxies-nav": "代理",
    "proxies-index": "代理",
    "maps": "地图",
    "games": "游戏",
    "gaming": "游戏",
    "imported": "专题",
    "archive": "导航",
    "shelf": "书架",
    "storage": "网盘",
}


def tags_for(rel: pathlib.PurePosixPath) -> list[str]:
    parts = rel.parts
    if len(parts) == 1:
        sec = SECTION.get(rel.stem)
        return ["储物间", sec] if sec else ["储物间"]
    top = parts[0]
    tags = ["储物间", SECTION.get(top, "导航")]
    return tags


FM = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)


def yaml_tags(tags: list[str]) -> str:
    return "tags:\n" + "".join(f"  - {json.dumps(t, ensure_ascii=False)}\n" for t in tags)


def main() -> int:
    dry = "--dry-run" in sys.argv
    changed = skipped = 0
    for path in sorted(DOCS.rglob("*.md")):
        rel = pathlib.PurePosixPath(path.relative_to(DOCS).as_posix())
        text = path.read_text(encoding="utf-8", errors="replace")
        tags = tags_for(rel)
        m = FM.match(text)
        if m:
            block = m.group(1)
            lines = block.splitlines()
            keep, drop = [], False
            for ln in lines:
                if re.match(r"^tags:", ln):
                    drop = True
                    continue
                if drop and (ln.startswith(("  ", "\t")) or not ln.strip()):
                    continue
                drop = False
                keep.append(ln)
            block2 = "\n".join(keep).rstrip("\n")
            new = "---\n" + (block2 + "\n" if block2 else "") + yaml_tags(tags) + "---\n" + text[m.end():]
        else:
            new = "---\n" + yaml_tags(tags) + "---\n\n" + text
        if not dry:
            path.write_text(new, encoding="utf-8")
        changed += 1
    print(f"tagged {changed} pages, skipped {skipped} (already tagged)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

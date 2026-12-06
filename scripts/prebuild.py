#!/usr/bin/env python3
"""构建前生成：把 `<!-- catalog:<group> -->` 标记渲染成静态卡片 HTML 写回页面。

取代原来的 MkDocs hook（hooks/catalog.py 的 on_page_markdown）。动机：Zensical 不支持
hooks（静默忽略），而这一步本质是「Markdown 之前把目录渲染进页面」，搬到构建之前就能
同时适配 mkdocs 与 zensical。

渲染逻辑仍然只有一份：直接 import hooks/catalog.py 里的 render_catalog()。
生成块用 `<!-- catalog-begin -->` / `<!-- catalog-end -->` 包住，重复执行会先删旧块
再写新块（幂等）。

用法：
    python3 scripts/prebuild.py            # 写回 docs/
    python3 scripts/prebuild.py --dry-run  # 只报告哪些页面会变
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CATALOG_PY = ROOT / "hooks" / "catalog.py"

MARKER = re.compile(r"<!--\s*catalog:([a-z]*)\s*-->")
BLOCK = re.compile(r"\n?<!-- catalog-begin -->.*?<!-- catalog-end -->\n?", re.S)
BEGIN = "<!-- catalog-begin -->"
END = "<!-- catalog-end -->"


def load_catalog_module():
    spec = importlib.util.spec_from_file_location("bmk_catalog", CATALOG_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def base_prefix() -> str:
    """站点子目录前缀：与 hook 里的 on_config 一致，取自 site_url 的路径部分。"""
    url = os.environ.get("SITE_URL", "")
    return urlparse(url).path.rstrip("/") if url else ""


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if not dry:
        from mc_content_policy import filter_tree
        filter_tree(DOCS, ROOT/'data/mc-content-policy.json')
    catalog = load_catalog_module()
    catalog.BASE = base_prefix()

    changed = 0
    for page in sorted(DOCS.rglob("*.md")):
        text = page.read_text(encoding="utf-8")
        markers = MARKER.findall(text)
        if not markers:
            continue
        if len(markers) > 1:
            print(f"[prebuild] {page}: 有 {len(markers)} 个标记，只处理第一个", file=sys.stderr)

        stripped = BLOCK.sub("", text)
        match = MARKER.search(stripped)
        if not match:
            continue
        rendered = catalog.render_catalog(match.group(1))
        block = f"\n{BEGIN}\n{rendered}\n{END}\n"
        updated = stripped[: match.end()] + block + stripped[match.end() :]

        if updated == text:
            continue
        changed += 1
        digest = hashlib.sha256(updated.encode()).hexdigest()[:8]
        print(f"[prebuild] {page.relative_to(ROOT)}: {match.group(1) or 'all'} -> "
              f"{len(rendered)} 字节  sha={digest}")
        if not dry:
            page.write_text(updated, encoding="utf-8")

    print(f"[prebuild] {'将更新' if dry else '已更新'} {changed} 个页面")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

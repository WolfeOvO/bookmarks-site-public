#!/usr/bin/env python3
"""把外站归档里残留的站内绝对链接改成相对链接（仅当目标在归档里存在）。

抓取 chonglangbiji 时保留了源站的 `/clients/xxx/`、`/downloads/` 这类根绝对路径，
在 docs.example.com 下它们会 404（既不在 /bookmarks/，也不在归档目录里）。
本脚本按当前文件位置算出到归档目标的相对路径，目标不存在的链接原样保留并列出。

用法：python3 scripts/fix_archive_links.py [--dry-run]
"""
from __future__ import annotations

import pathlib
import posixpath
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "docs/archive"
LINK_RE = re.compile(r"\]\((/[^)\s#]+)\)")
# 只处理这些前缀（归档站自身的站内路径），其余如 /bookmarks/ 不动
PREFIXES = ("/clients/", "/downloads/", "/guide/", "/compare/", "/alternatives/", "/free-vpn/", "/howto/", "/glossary/", "/about/")


def target_path(site_path: str) -> pathlib.Path:
    """归档内的站内路径 -> 文件路径（目录或 .md）。"""
    rel = site_path.strip("/")
    base = ARCHIVE / rel.split("/", 1)[0] if False else None  # 占位，实际按归档站分组
    return ARCHIVE / rel


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    changed_files = 0
    changed_links = 0
    missing: list[tuple[str, str]] = []

    for p in sorted(ARCHIVE.rglob("*.md")):
        text = p.read_text(encoding="utf-8")
        # 归档目录结构：docs/archive/<site>/<原站路径>/index.md
        parts = p.relative_to(ARCHIVE).parts
        if len(parts) < 3:
            continue
        site = parts[0]
        site_root = ARCHIVE / site
        cur_dir = p.parent

        def repl(m: re.Match[str]) -> str:
            nonlocal changed_links
            path = m.group(1)
            if not path.startswith(PREFIXES):
                return m.group(0)
            rel = path.strip("/")
            cand = site_root / rel
            if not (cand.exists() or (cand / "index.md").exists() or cand.with_suffix(".md").exists()):
                missing.append((p.relative_to(ARCHIVE).as_posix(), path))
                return m.group(0)
            cur_rel = cur_dir.relative_to(site_root).as_posix()
            new = posixpath.relpath("/" + rel, "/" + cur_rel)
            if path.endswith("/") and not new.endswith("/"):
                new += "/"
            if new == path:
                return m.group(0)
            changed_links += 1
            return f"]({new})"

        new_text = LINK_RE.sub(repl, text)
        if new_text != text:
            changed_files += 1
            if not dry:
                p.write_text(new_text, encoding="utf-8")

    print(f"{'[dry-run] ' if dry else ''}改写 {changed_links} 条链接，涉及 {changed_files} 个文件")
    if missing:
        print(f"目标不存在的链接 {len(missing)} 条（保持原样）：")
        for f, path in missing[:15]:
            print(f"  {f}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

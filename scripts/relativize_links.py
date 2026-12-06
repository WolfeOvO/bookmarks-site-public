#!/usr/bin/env python3
"""把 docs/ 里指向站内的绝对链接（/foo/）改成相对链接。

站点要挂到 docs.example.com/bookmarks/ 子路径，MkDocs 只会对「相对写法」的
链接做跨页重写；绝对写法会原样输出，换前缀后必然 404。相对写法同时让站点在
任意挂载点（本地预览、子路径、独立域）都能工作。

只改「站内且目标存在」的链接：
  - 跳 //cdn... 、http(s):// 、mailto:、#anchor 不动
  - /api/、/fleet-fonts/ 等运行时接口不动（由 nginx 在根路径提供）
  - 目标文件不存在时不动并打印，便于人工判断是外链还是坏链

用法： python3 scripts/relativize_links.py [--apply]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
KEEP_PREFIX = ("/api/", "/fleet-fonts/", "/assets/", "/javascripts/", "/stylesheets/")
MD_LINK = re.compile(r"(\]\()(/[^)\s]+)(\))")
HTML_ATTR = re.compile(r'(\b(?:href|src)=)(["\'])(/[^"\'\s]+)\2')

changed_total = 0
missing: list[tuple[str, str]] = []


def target_exists(path: str) -> bool:
    p = path.strip("/")
    if not p:
        return True
    cand = DOCS / p
    if cand.is_dir():
        return (cand / "index.md").exists() or any(cand.iterdir())
    if cand.suffix == ".md":
        return cand.exists()
    for suf in ("", ".md", "/index.md"):
        if (DOCS / (p + suf)).exists():
            return True
    return False


def relative(target: str, base_dir: str) -> str:
    """把 /foo/bar/ 换成从 base_dir（URL 目录，形如 /maps/guide/）出发的相对路径。"""
    import posixpath

    tgt = target.split("?")[0].split("#")[0]
    frag = target[len(tgt):]
    trail = tgt.endswith("/")
    rel = posixpath.relpath(tgt.strip("/"), base_dir.strip("/") or ".")
    if rel == ".":
        rel = "./"
    elif trail and not rel.endswith("/"):
        rel += "/"
    return rel + frag


def page_base(md: Path) -> str:
    rel = md.relative_to(DOCS).as_posix()
    if rel == "index.md":
        return "/"
    if rel.endswith("/index.md"):
        return "/" + rel[: -len("index.md")]
    return "/" + rel[: -len(".md")].rstrip("/") + "/"


def rewrite(md: Path, apply: bool) -> int:
    text = md.read_text(encoding="utf-8")
    base = page_base(md)
    n = 0

    def fix_md(m: re.Match) -> str:
        nonlocal n
        url = m.group(2)
        if url.startswith("//") or url.startswith(KEEP_PREFIX):
            return m.group(0)
        if not target_exists(url):
            missing.append((str(md.relative_to(DOCS)), url))
            return m.group(0)
        n += 1
        return m.group(1) + relative(url, base) + m.group(3)

    def fix_html(m: re.Match) -> str:
        nonlocal n
        url = m.group(3)
        if url.startswith("//") or url.startswith(KEEP_PREFIX):
            return m.group(0)
        if not target_exists(url):
            missing.append((str(md.relative_to(DOCS)), url))
            return m.group(0)
        n += 1
        return m.group(1) + m.group(2) + relative(url, base) + m.group(2)

    new = HTML_ATTR.sub(fix_html, MD_LINK.sub(fix_md, text))
    if n and apply:
        md.write_text(new, encoding="utf-8")
    return n


def main() -> None:
    apply = "--apply" in sys.argv
    total = 0
    per_file: list[tuple[str, int]] = []
    for md in sorted(DOCS.rglob("*.md")):
        c = rewrite(md, apply)
        if c:
            total += c
            per_file.append((str(md.relative_to(DOCS)), c))
    for name, c in per_file:
        print(f"{c:4d}  {name}")
    print(f"\n{'改写' if apply else '将改写'} {total} 处，涉及 {len(per_file)} 个文件")
    if missing:
        print(f"目标不存在、未改动 {len(missing)} 处：")
        for f, u in missing[:40]:
            print("  ", f, "->", u)


if __name__ == "__main__":
    main()

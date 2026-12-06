#!/usr/bin/env python3
"""Zensical 预览站（/bookmarks/new）越界链接修复 + 闸门。

背景：MkDocs 把 Markdown 里的相对链接**原样输出**，Zensical 则按「源文件所在目录」解析后
再输出成相对页面 URL 的形式。于是根目录页之间互相引用时（`docs/shelf.md` 里写
`](../academic/)`），Zensical 会输出 `../../academic/`：从 `/bookmarks/new/shelf/` 出发
两个 `..` 就跳出了 `/bookmarks/new/`，浏览器落到**旧版** `/bookmarks/academic/`。
图片同理（`../../assets/…` → `../../../assets/…`，去旧站取图）。

本脚本在构建后把这类「解析后落在 /bookmarks/ 但不在 /bookmarks/new/ 下」的地址重写成
`/bookmarks/new/…` 绝对路径（仅当目标在产物里真实存在），然后断言不再有越界地址。
有任何残留即 exit 1，deploy-new.sh 会中止。

用法：python3 scripts/fix_new_paths.py zpreview-site
"""
from __future__ import annotations

import html
import pathlib
import posixpath
import re
import sys

PREFIX = "/bookmarks/new/"
SITE_PREFIX = "/bookmarks/"
ATTR_RE = re.compile(r'\b(href|src)="([^"]*)"')
SKIP_PREFIX = ("#", "mailto:", "javascript:", "tel:", "data:", "http://", "https://", "//")
# 站点级共享资源，不属于 /new 的产物，允许指向根
ALLOW_PREFIX = ("/fleet-fonts/", "/api/")


def page_url(rel: str) -> str:
    """产物相对路径 -> 页面 URL 路径（目录页去掉 index.html）。"""
    p = PREFIX + rel
    if p.endswith("/index.html"):
        p = p[: -len("index.html")]
    return p


def resolve(base_page: str, value: str) -> str:
    """按浏览器语义解析相对地址（忽略 query/hash），并检测是否越过站点根。"""
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_page) + "/", value))


def exists(root: pathlib.Path, site_path: str) -> bool:
    """site_path 形如 /bookmarks/new/xxx/，判断产物里是否有对应文件。"""
    if not site_path.startswith(PREFIX):
        return False
    rel = site_path[len(PREFIX) :]
    cand = root / rel
    if rel.endswith("/") or rel == "":
        return (cand / "index.html").is_file()
    return cand.is_file() or (cand / "index.html").is_file()


def main() -> int:
    if len(sys.argv) != 2:
        print("用法：fix_new_paths.py <预览产物目录>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1])
    if not root.is_dir():
        print(f"目录不存在：{root}", file=sys.stderr)
        return 2

    fixed = 0
    touched = 0
    leftover: list[tuple[str, str]] = []

    for p in sorted(root.rglob("*.html")):
        rel = p.relative_to(root).as_posix()
        url = page_url(rel)
        text = p.read_text(encoding="utf-8", errors="replace")
        changed = False

        def repl(m: re.Match[str]) -> str:
            nonlocal fixed, changed
            attr, raw = m.group(1), m.group(2)
            value = html.unescape(raw)
            if not value or value.startswith(SKIP_PREFIX) or value.startswith(ALLOW_PREFIX):
                return m.group(0)
            path, sep, tail = value.partition("#")
            path = path.split("?", 1)[0]
            if not path:
                return m.group(0)
            target = resolve(url, path)
            # normpath 会吃掉尾斜杠，"回到 /new 根"的链接变成 /bookmarks/new
            if target == PREFIX.rstrip("/") or target.startswith(PREFIX):
                return m.group(0)
            if not target.startswith(SITE_PREFIX):
                return m.group(0)
            # 越界：落在 /bookmarks/ 下但不在 /bookmarks/new/ 下
            candidate = PREFIX + target[len(SITE_PREFIX) :]
            if exists(root, candidate):
                if path.endswith("/") and not candidate.endswith("/"):
                    candidate += "/"
                fixed += 1
                changed = True
                new = candidate + ("#" + tail if sep else "")
                return f'{attr}="{html.escape(new, quote=True)}"'
            leftover.append((rel, value))
            return m.group(0)

        new_text = ATTR_RE.sub(repl, text)
        if changed:
            p.write_text(new_text, encoding="utf-8")
            touched += 1

    print(f"修复越界链接/资源 {fixed} 处，涉及 {touched} 个页面")
    if leftover:
        print(f"仍有 {len(leftover)} 处越界且目标不存在：")
        for rel, value in leftover[:20]:
            print(f"  {rel}: {value}")
        print("NEW_SCOPE_FAILED")
        return 1
    print("NEW_SCOPE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

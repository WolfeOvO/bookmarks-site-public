#!/usr/bin/env python3
"""主站（MkDocs）与预览站（Zensical）产物一致性闸门。

比对两件事：
1. HTML 页面集合（相对路径）必须完全一致；
2. 每个页面的站内链接集合必须一致 —— 这一条能抓住「导航配置漂移」这类问题：
   页面文件都在、正文都一样，但侧栏少了整节入口（2026-11-01 的「代理导航」事故）。

相对链接按页面自身路径解析后再比（MkDocs 写 `..`、Zensical 写 `./..`，不解析会全站误报）。

用法：python3 scripts/check_parity.py site zpreview-site
"""
from __future__ import annotations

import html
import pathlib
import posixpath
import re
import sys

IGNORE_EXT = {
    ".css", ".js", ".mjs", ".map", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
    ".ico", ".woff", ".woff2", ".ttf", ".otf", ".xml", ".json", ".txt", ".pdf",
    ".zip", ".gz", ".br",
}
LINK_RE = re.compile(r'<a[^>]+href="([^"]+)"', re.I)


def norm(href: str, base: str) -> str | None:
    h = html.unescape(href.strip())
    h = h.split("#", 1)[0].split("?", 1)[0]
    if not h or h.startswith(("mailto:", "javascript:", "tel:", "data:")):
        return None
    if h.startswith("//") or h.startswith(("http://", "https://")):
        return None  # 外链与 CDN 资源不比
    if pathlib.PurePosixPath(h).suffix.lower() in IGNORE_EXT:
        return None
    path = h if h.startswith("/") else posixpath.join(base, h)
    path = posixpath.normpath(path)
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    if not path.startswith("/"):
        path = "/" + path
    if path == "/":
        return None  # 首页链接：两个生成器的 logo/标题写法不同，不作为导航漂移判据
    if not pathlib.PurePosixPath(path).suffix and not path.endswith("/"):
        path += "/"  # use_directory_urls：无后缀路径等价于目录页，MkDocs 会漏尾斜杠
    return path


def pages(root: pathlib.Path) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for p in root.rglob("*.html"):
        rel = p.relative_to(root).as_posix()
        if rel == "404.html":
            continue
        base = posixpath.dirname("/" + rel) or "/"
        raw = LINK_RE.findall(p.read_text(encoding="utf-8", errors="replace"))
        out[rel] = {n for n in (norm(h, base) for h in raw) if n}
    return out


def main() -> int:
    if len(sys.argv) != 3:
        print("用法：check_parity.py <主站产物目录> <预览产物目录>", file=sys.stderr)
        return 2
    a_root, b_root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    for r in (a_root, b_root):
        if not r.is_dir():
            print(f"目录不存在：{r}", file=sys.stderr)
            return 2

    a, b = pages(a_root), pages(b_root)
    fail = 0

    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    if only_a or only_b:
        fail = 1
        print(f"页面集合不一致：主站独有 {len(only_a)}、预览独有 {len(only_b)}")
        for x in only_a[:10]:
            print("  主站独有", x)
        for x in only_b[:10]:
            print("  预览独有", x)
    else:
        print(f"页面集合一致：{len(a)} 页")

    link_diffs = 0
    for rel in sorted(set(a) & set(b)):
        miss = sorted(a[rel] - b[rel])
        extra = sorted(b[rel] - a[rel])
        if miss or extra:
            link_diffs += 1
            if link_diffs <= 8:
                print(f"链接集合不一致 {rel}")
                for x in miss[:6]:
                    print("  预览缺", x)
                for x in extra[:6]:
                    print("  预览多", x)
    if link_diffs:
        fail = 1
        print(f"链接集合不一致的页面：{link_diffs}")
    else:
        print("所有页面站内链接集合一致")

    print("PARITY_OK" if fail == 0 else "PARITY_FAILED")
    return fail


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""站内相对链接闸门：找出「源文件里能解析、生成 HTML 后却 404」的相对链接。

原因：MkDocs 把 `docs/shelf.md` 发布到 `/shelf/`，但正文里的 `](academic/)` 会原样输出，
浏览器按页面 URL 解析成 `/shelf/academic/`，而页面其实在 `/academic/`。Zensical 会自动
改写成 `../academic/`，两个生成器因此产出不同的链接——这类链接一律按页面 URL 校验，
源目录解析通过不算数。

用法：python3 scripts/check_links.py [docs_dir]
"""
from __future__ import annotations

import pathlib
import posixpath
import re
import sys

LINK_RE = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
CODE_RE = re.compile(r"```.*?```", re.S)


def url_dir_of(rel_md: str) -> str:
    stem = rel_md[: -len(".md")]
    if stem == "index":
        return "/"
    if stem.endswith("/index"):
        return "/" + stem[: -len("index")]
    return "/" + stem + "/"


def main() -> int:
    docs = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1] / 'docs'
    if not docs.is_dir():
        print(f"docs 目录不存在：{docs}", file=sys.stderr)
        return 2

    bad: list[tuple[str, str, str]] = []
    for p in sorted(docs.rglob("*.md")):
        rel = p.relative_to(docs).as_posix()
        url_dir = url_dir_of(rel)
        txt = CODE_RE.sub("", p.read_text(encoding="utf-8", errors="replace"))
        for m in LINK_RE.finditer(txt):
            t = m.group(1)
            if t.startswith(("<", "http://", "https://", "mailto:", "#", "tel:", "/", "{{")):
                continue
            if pathlib.PurePosixPath(t).suffix == ".md":
                continue
            path = t.split("#", 1)[0].split("?", 1)[0]
            if not path:
                continue
            target = posixpath.normpath(posixpath.join(url_dir, path)).strip("/")
            ok = (
                (docs / (target + ".md")).exists()
                or (docs / target / "index.md").exists()
                or (docs / target).is_dir()
            )
            if not ok:
                bad.append((rel, t, "/" + target + "/"))

    if bad:
        print(f"生成后会 404 的站内相对链接：{len(bad)}")
        for f, t, target in bad:
            print(f"  {f}: ]({t})  ->  https://<site>{target}")
        print("LINKCHECK_FAILED")
        return 1
    print(f"站内相对链接全部可达（{docs}）")
    print("LINKCHECK_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

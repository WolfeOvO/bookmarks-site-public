#!/usr/bin/env python3
"""构建后处理（储物间）：生成 MiniSearch 索引 + 给自定义资源加内容哈希。

取代原来的 MkDocs hook（hooks/catalog.py 的 on_page_content / on_post_build）。
动机：Zensical 不支持 hooks。两步都只是对 site/ 做事，搬到构建之后即可两种构建器通用。

1. search/bmk-index.json —— 逐页从 `<article class="md-content__inner md-typeset">` 抽正文，
   结构与旧 hook 完全一致：[{location, title, text}]，text 截断 20000 字符。
   前端 javascripts/search.js 用 MiniSearch 读它，格式不能变。
2. 资源哈希 —— assets/stylesheets/extra*.css 与 javascripts/*.js 算 sha256 前 8 位另存，
   并改写 HTML / JS / CSS 里的引用（CDN 按文件名缓存，同名会长期发旧版本）。

用法：
    python3 scripts/postbuild.py [site_dir]         # 默认 site
    python3 scripts/postbuild.py site --no-search   # 只做资源哈希
    python3 scripts/postbuild.py site --no-hash     # 只做搜索索引
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PY = ROOT / "hooks" / "catalog.py"

ARTICLE = re.compile(r'<article[^>]*class="[^"]*md-content__inner[^"]*"[^>]*>(.*?)</article>', re.S)
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
SKIP_PREFIX = ("assets/", "javascripts/", "search/")
SKIP_FILES = {"404.html"}          # MkDocs 不把 404 当 page，旧 hook 也不收集


def _plain_text(html_text: str) -> str:
    """与 hooks/catalog.py 的 _plain_text 一致：去掉锚点、脚本、标签后压空白。"""
    text = re.sub(r'(?is)<a[^>]*class="headerlink"[^>]*>.*?</a>', " ", html_text)
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    # 代理目录的实时占位由浏览器填充，别让「读取中…」进搜索索引
    return text.replace("读取中…", "").strip()


def _title_of(article_html: str, full_html: str, location: str) -> str:
    # 旧 hook 用的是 page.meta['title'] / page.title，对应 Material 的 <title> 前缀；
    # h1 可能带副标题（首页）或与 front matter 不同，所以 <title> 优先。
    m = TITLE.search(full_html)
    if m:
        title = _plain_text(m.group(1))
        if title:
            head = title.split(" - ")[0].strip()
            if head:
                return head
    m = H1.search(article_html)
    if m:
        title = _plain_text(m.group(1))
        if title:
            return title
    return location


def _location(rel: str) -> str:
    if rel == "index.html":
        return ""
    if rel.endswith("/index.html"):
        return rel[: -len("index.html")]
    return rel


def build_search_index(site: Path) -> int:
    docs = []
    for page in sorted(site.rglob("*.html")):
        rel = page.relative_to(site).as_posix()
        if rel.startswith(SKIP_PREFIX) or rel in SKIP_FILES:
            continue
        text = page.read_text(encoding="utf-8", errors="ignore")
        m = ARTICLE.search(text)
        body = m.group(1) if m else text
        location = _location(rel)
        docs.append({
            "location": location,
            "title": _title_of(body, text, location),
            "text": _plain_text(body)[: (1200 if location.startswith("archive/") else 20000)],
        })
    out = site / "search" / "bmk-index.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    # 首页（location 为空）排最前，其余按路径排序：稳定、可复现。
    # （旧 hook 用的是 MkDocs 的构建顺序，内容与标题一致，仅并列时的先后可能不同。）
    docs.sort(key=lambda d: (d["location"] != "", d["location"]))
    out.write_text(json.dumps(docs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(docs)


def hash_assets(site: Path) -> dict[str, str]:
    import hashlib

    targets = list((site / "assets" / "stylesheets").glob("extra*.css")) + list(
        (site / "javascripts").glob("*.js")
    )
    mapping: dict[str, str] = {}
    for path in targets:
        if re.search(r"\.[0-9a-f]{8}\.(css|js)$", path.name):
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
        new_name = f"{path.stem}.{digest}{path.suffix}"
        new_path = path.with_name(new_name)
        if not new_path.exists():
            new_path.write_bytes(path.read_bytes())
        mapping[path.name] = new_name
    if not mapping:
        return mapping

    files = list(site.rglob("*.html"))
    files += list((site / "javascripts").glob("*.js"))
    files += list((site / "assets" / "stylesheets").glob("*.css"))
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        updated = text
        for old, new in mapping.items():
            updated = updated.replace(old, new)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
    return mapping


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if not a.startswith("-")]
    flags = {a for a in argv[1:] if a.startswith("-")}
    site = Path(args[0] if args else "site")
    if not site.is_dir():
        print(f"[postbuild] site 目录不存在：{site}", file=sys.stderr)
        return 1

    if "--no-search" not in flags:
        count = build_search_index(site)
        print(f"[postbuild] search/bmk-index.json: {count} 个页面")
    if "--no-hash" not in flags:
        mapping = hash_assets(site)
        print(f"[postbuild] hashed={len(mapping)} files: "
              + ", ".join(sorted(mapping.values())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

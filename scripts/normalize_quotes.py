#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一文档引号："" -> 「」，'' -> 『』（含弯引号），跳过代码/HTML/链接目标/URL。

整篇保护式处理：先屏蔽围栏代码、行内代码、HTML 标签（含跨行）、链接目标、
裸 URL 与模板占位，再逐行成对替换引号，最后还原。frontmatter 原样保留。

用法：
  python3 scripts/normalize_quotes.py            # dry-run，只统计
  python3 scripts/normalize_quotes.py --apply    # 就地改写 docs/**/*.md
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

PROTECT_PATTERNS = [
    re.compile(r"^(?:[ \t]*(?:```|~~~)[^\n]*\n.*?^[ \t]*(?:```|~~~)[^\n]*$)", re.S | re.M),  # 围栏代码
    re.compile(r"<!--.*?-->", re.S),                       # HTML 注释
    re.compile(r"^[ \t]*!!![^\n]*", re.M),                  # admonition 标题行（语法引号不可改）
    re.compile(r"^[ \t]*===[^\n]*", re.M),                  # pymdownx.tabbed 标签行（同上）
    re.compile(r"<script\b[^>]*>.*?</script\s*>", re.S | re.I),  # 内嵌脚本 / JSON
    re.compile(r"<style\b[^>]*>.*?</style\s*>", re.S | re.I),    # 内嵌样式
    re.compile(r"<pre\b[^>]*>.*?</pre\s*>", re.S | re.I),        # 预格式块
    re.compile(r"<code\b[^>]*>.*?</code\s*>", re.S | re.I),
    re.compile(r"<[a-zA-Z/!?][^>]*>", re.S),                # HTML 标签（可跨行）
    re.compile(r"`[^`\n]*`"),                               # 行内代码
    re.compile(r"\]\([^)\n]*\)"),                           # Markdown 链接目标
    re.compile(r"https?://[^\s)>\]]+"),                     # 裸 URL
    re.compile(r"\{\{[^}\n]*\}\}|\{%[^%\n]*%\}|\{[^{}\n]*\}"),  # 模板占位
]


def protect(text: str) -> tuple[str, list[str]]:
    saved: list[str] = []

    def repl(m: re.Match) -> str:
        saved.append(m.group(0))
        return f"\ue000{len(saved) - 1}\ue001"

    for pat in PROTECT_PATTERNS:
        text = pat.sub(repl, text)
    return text, saved


def restore(text: str, saved: list[str]) -> str:
    for _ in range(8):
        new = re.sub(r"\ue000(\d+)\ue001", lambda m: saved[int(m.group(1))], text)
        if new == text:
            break
        text = new
    return text


def convert(text: str) -> str:
    """逐行成对替换；撇号（字母之间）保持原样。"""
    out_lines = []
    for line in text.split("\n"):
        buf = []
        open_double = True
        open_single = True
        for i, ch in enumerate(line):
            prev = line[i - 1] if i else ""
            nxt = line[i + 1] if i + 1 < len(line) else ""
            if ch == "“":
                buf.append("「")
            elif ch == "”":
                buf.append("」")
            elif ch in ("‘", "’"):
                if not open_single:
                    buf.append("』")
                    open_single = True
                elif prev.isascii() and prev.isalnum():
                    buf.append(ch)  # 所有格 / 缩写撇号
                else:
                    buf.append("『")
                    open_single = False
            elif ch == '"':
                if prev.isdigit() and (not nxt or not nxt.isalnum()):
                    buf.append('"')  # 英寸记号
                elif prev and not prev.isspace() and (not nxt or nxt in "，。；：、！？）】」』.,;:!?) "):
                    buf.append("」")  # 落单的右引号
                    open_double = True
                else:
                    buf.append("「" if open_double else "」")
                    open_double = not open_double
            elif ch == "'":
                if not open_single:
                    buf.append("』")
                    open_single = True
                elif prev.isascii() and prev.isalnum():
                    buf.append("'")
                else:
                    buf.append("『")
                    open_single = False
            else:
                buf.append(ch)
        out_lines.append("".join(buf))
    return "\n".join(out_lines)


def split_frontmatter(text: str) -> tuple[str, str]:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[: end + 5], text[end + 5 :]
    return "", text


def process_text(text: str) -> tuple[str, int]:
    front, body = split_frontmatter(text)
    protected, saved = protect(body)
    before = sum(protected.count(c) for c in "\"'“”‘’")
    new = convert(protected)
    new = restore(new, saved)
    return front + new, before


def process_file(path: Path, apply: bool) -> tuple[bool, int]:
    text = path.read_text()
    new, quotes = process_text(text)
    changed = new != text
    if apply and changed:
        path.write_text(new)
    return changed, quotes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    # 归档区是外部站点原文，保持原样，不做引号规范化
    files = [f for f in sorted(DOCS.rglob("*.md")) if "archive" not in f.parts]
    changed_files = []
    total_quotes = 0
    for f in files:
        changed, quotes = process_file(f, args.apply)
        total_quotes += quotes
        if changed:
            changed_files.append(str(f.relative_to(ROOT)))
    for name in changed_files:
        print(name)
    print(f"\n文件 {len(files)}，待改写 {len(changed_files)}，可转换引号 {total_quotes}；apply={args.apply}")


if __name__ == "__main__":
    main()

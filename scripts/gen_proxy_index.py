#!/usr/bin/env python3
"""Generate the searchable MkDocs proxy index from the authoritative catalog.

Use --output to stage a preview without changing production documentation.
Only names, descriptions, aliases, platforms and catalog status are rendered;
release versions and other build-time snapshots deliberately remain absent.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = ROOT / "data/proxy_catalog.json"
DEFAULT_OUTPUT = ROOT / "docs" / "proxies-index.md"
CATEGORIES = (
    ("desktop", "桌面客户端"), ("android", "Android"), ("apple", "Apple 平台"),
    ("router", "路由器与 OpenWrt"), ("root", "Android Root 模块"),
    ("special", "HarmonyOS 与 SteamOS"), ("core", "代理核心"),
    ("tunnel", "VPN 与隧道工具"), ("browser", "浏览器代理扩展"),
    ("tools", "面板与订阅工具"), ("rules", "规则集与脚本"),
)


def validate(catalog: dict) -> None:
    """Reject corrupt catalogs before touching a previously valid page."""
    if not isinstance(catalog, dict) or not isinstance(catalog.get("entries"), list) or not catalog["entries"]:
        raise ValueError("catalog entries must be a non-empty list")
    seen = set()
    for item in catalog["entries"]:
        if not isinstance(item, dict):
            raise ValueError("catalog entry must be an object")
        for key in ("id", "name", "category", "url", "desc", "status"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"entry {key} must be a non-empty string")
        if item["id"] in seen:
            raise ValueError(f'duplicate id: {item["id"]}')
        seen.add(item["id"])
        for key in ("platforms", "aliases"):
            values = item.get(key, []) if key == "aliases" else item.get(key)
            if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
                raise ValueError(f'{item["id"]}: {key} must be a list of strings')
        url = item["url"]
        try:
            parsed = urlsplit(url)
            valid = parsed.scheme.lower() in {"http", "https"} and bool(parsed.hostname)
        except ValueError:
            valid = False
        if not valid or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in url):
            raise ValueError(f'{item["id"]}: URL must be an absolute HTTP(S) URL without whitespace or controls')


def escape_text(text: str) -> str:
    """Escape once, before joining fields, so literal aliases survive Markdown."""
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"([\\`*_\[\]])", r"\\\1", text)


def code_span(text: str) -> str:
    """Use a longer delimiter when catalog platform/status contains backticks."""
    delimiter = "`" * (max((len(run) for run in re.findall(r"`+", text)), default=0) + 1)
    return f"{delimiter}{text}{delimiter}"


def link_target(url: str) -> str:
    """Keep ordinary official URLs unchanged, escape Markdown delimiters only."""
    url = url.replace("<", "%3C").replace(">", "%3E")
    return html.escape(url, quote=False).replace("(", r"\(").replace(")", r"\)")


def render(catalog: dict) -> str:
    """Render a static index without reading release snapshot data."""
    validate(catalog)
    entries = catalog["entries"]
    lines = [
        "---", "title: 代理项目名称索引",
        f"description: {len(entries)} 个代理工具和项目的静态名称索引，按分类浏览与复制官方链接。",
        "tags:", '  - "储物间"', '  - "代理"', "---", "",
        "# 代理项目名称索引", "",
        f"*静态索引 · {len(entries)} 个项目 · 按分类浏览与复制官方链接*", "",
        "此页与[代理工具目录](../proxies/)使用同一份目录数据。", "",
    ]
    known = dict(CATEGORIES)
    extra = sorted({e["category"] for e in entries} - known.keys())
    categories = (*CATEGORIES, *((key, f"其他分类：{key}") for key in extra))
    for category, title in categories:
        group = sorted((e for e in entries if e["category"] == category), key=lambda e: (e["name"].casefold(), e["id"]))
        if not group:
            continue
        lines += [f"## {escape_text(title)}", ""]
        for item in group:
            aliases = "；别名：" + "、".join(escape_text(alias) for alias in item["aliases"]) if item.get("aliases") else ""
            platforms = "、".join(" ".join(value.split()) for value in item["platforms"])
            status = " ".join(item["status"].split())
            metadata = code_span(f"<{platforms} · {status}>")
            lines.append(f'- **[{escape_text(item["name"])}]({link_target(item["url"])})** — {escape_text(item["desc"])}{aliases} {metadata}')
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        text = render(catalog)
        args.output.write_text(text, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print(f"WROTE {args.output} ({len(catalog['entries'])} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

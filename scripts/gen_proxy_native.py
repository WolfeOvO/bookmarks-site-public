#!/usr/bin/env python3
"""把 proxy_catalog.json 渲染成 Material 原生页面（tab / 高亮块 / grid cards / 表格）。

取代原来的 `<!-- catalog:* -->` + catalog.js 交互目录：内容在构建前就写成静态
Markdown，页面只依赖 Material 自带组件，MkDocs 与 Zensical 表现一致。

用法：
    python3 scripts/gen_proxy_native.py            # 写回 docs/
    python3 scripts/gen_proxy_native.py --dry-run  # 只报告
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITHUB: dict = {}
_gh = ROOT / "data" / "github.json"
if _gh.exists():
    GITHUB = json.loads(_gh.read_text(encoding="utf-8"))
DOCS = ROOT / "docs"
DATA = ROOT / "data/proxy_catalog.json"

CATEGORIES = [
    ("desktop", "桌面客户端", "Windows、macOS、Linux 上的图形客户端与终端工具。"),
    ("android", "Android 客户端", "Android 手机与平板上的客户端、订阅管理与内核工具。"),
    ("apple", "Apple 平台", "iPhone、iPad、Mac 与 Apple TV 上的客户端。"),
    ("special", "HarmonyOS 与 SteamOS", "HarmonyOS NEXT 与 SteamOS 上的客户端。"),
    ("router", "路由器与 OpenWrt", "OpenWrt、Asuswrt-Merlin 路由器上的透明代理插件与面板。"),
    ("root", "Android Root 模块", "Magisk / KernelSU 模块，接管 Android 全局流量。"),
    ("core", "代理核心", "代理内核与协议实现，供客户端或脚本调用。"),
    ("tunnel", "VPN 与隧道工具", "VPN 与隧道工具，覆盖 WireGuard、Tailscale 等场景。"),
    ("browser", "浏览器代理扩展", "Chrome、Firefox、Edge 的代理切换扩展。"),
    ("tools", "面板、订阅与部署工具", "订阅转换、管理面板、测速、配置生成与服务端一键部署脚本。"),
    ("rules", "规则集与脚本", "Mihomo、sing-box、Surge 等规则集与脚本。"),
]

CAT_TITLES = {slug: title for slug, title, _ in CATEGORIES}

# 规则集的「平台」其实是适用核心，tab 标签换个说法
TAB_PREFIX = {"rules": "适配 "}

# 每个分类只展示这些平台的 tab，其余平台并进「其他平台」
ALLOWED = {
    "desktop": ["Windows", "macOS", "Linux", "FreeBSD"],
    "android": ["Android", "Android Root"],
    "apple": ["iOS", "iPadOS", "macOS", "tvOS"],
    "special": ["HarmonyOS NEXT", "SteamOS"],
    "router": ["OpenWrt", "Asuswrt-Merlin"],
    "root": ["Android Root"],
    "core": ["Windows", "macOS", "Linux", "Android", "FreeBSD", "OpenWrt"],
    "tunnel": ["Windows", "macOS", "Linux", "Android", "iOS"],
    "browser": ["Chrome", "Firefox", "Edge"],
    "tools": ["Web", "Windows", "macOS", "Linux", "Android"],
    "rules": None,
}

# 跨分类客户端：目录里每个项目只有一个主分类，但很多客户端同时提供别的平台安装包
# （FlClash 主分类是 desktop，却也有 Android APK）。只按主分类归类会让用户在对应平台页
# 找不到它们，所以客户端类页面额外补一个「跨平台」tab。2026-11-02 用户问「安卓页怎么没有 FlClash」。
CLIENT_CATS = ["desktop", "android", "apple"]
# 判据平台：只认「这一页专属」的平台，Windows/macOS/Linux 这种人人都有的不算，
# 否则 Apple 页会多出 60 多个桌面客户端。
CROSS_PLATFORMS = {
    "desktop": ["Windows", "Linux", "FreeBSD"],
    "android": ["Android"],
    "apple": ["iOS", "iPadOS", "tvOS"],
}


def indent(text: str, spaces: int = 4) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line.strip() else "" for line in text.splitlines())


def github_repo(entry: dict) -> str:
    """条目对应的 GitHub owner/repo；不是 GitHub 项目就返回空串（那些保留目录数据）。"""
    for value in (entry.get("repository"), entry.get("url")):
        m = re.search(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", value or "")
        if m:
            return f"{m.group(1)}/{m.group(2).removesuffix('.git')}"
    return ""


def rel_icon(entry: dict) -> str:
    icon = entry.get("icon") or ""
    if not icon:
        return ""
    return f'<img class="proxy-icon" src="../../assets{icon}" alt="" width="24" height="24" loading="lazy"> '


def fmt_stars(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return str(n)


def card(entry: dict) -> str:
    name = entry["name"]
    url = f"d/{entry['id']}.md"
    desc = (entry.get("desc") or "").strip().rstrip("。")
    gh = GITHUB.get(entry["id"]) or {}
    repo = gh.get("repo") or {}
    rel = (gh.get("releases") or [{}])[0]
    version = rel.get("tag") or entry.get("version")
    date = str(rel.get("published_at") or entry.get("release_date") or "")[:10]
    bits = [entry.get("family"), version, date, entry.get("license")]
    meta = " · ".join(b for b in bits if b)
    if repo.get("stars") is not None:
        meta = f"★ {fmt_stars(repo['stars'])}" + (f" · {meta}" if meta else "")
    status = "已归档" if repo.get("archived") else (entry.get("status") or "")
    if status and status != "公开仓库":
        meta = f"{meta} · **{status}**" if meta else f"**{status}**"
    lines = [f"-   {rel_icon(entry)}**[{name}]({url})**", "", "    ---", ""]
    if desc:
        lines += [f"    {desc}", ""]
    repo_slug = github_repo(entry)
    if repo_slug:
        # 版本、日期、许可、星标全部由 proxy_realtime.js 现场向 GitHub 取，不用构建快照
        lines += [
            f'    <span class="proxy-meta" data-live="card" data-repo="{repo_slug}"'
            f' data-family="{entry.get("family") or ""}">读取中…</span>',
            "",
        ]
    elif meta:
        lines += [f'    <span class="proxy-meta">{meta}</span>', ""]
    return "\n".join(lines).rstrip()


def sort_key(entry: dict):
    return (entry.get("release_date") or "0000-00-00", entry["name"].lower())


def tab_groups(entries: list[dict], allowed=None, max_tabs: int = 6) -> list[tuple[str, list[dict]]]:
    """按平台分桶；只保留本分类关心的平台，过多的 tab 与落单项目并进「其他平台」。"""
    buckets = defaultdict(list)
    for e in entries:
        for p in e.get("platforms") or ["未标注"]:
            if allowed and p not in allowed:
                continue
            buckets[p].append(e)
    ordered = sorted(buckets.items(), key=lambda kv: -len(kv[1]))
    keep, extra = ordered[:max_tabs], ordered[max_tabs:]
    groups = [(p, sorted(v, key=sort_key, reverse=True)) for p, v in keep]
    covered = {e["id"] for _p, items in keep for e in items}
    rest, seen = [], set()
    for _p, items in extra:
        for e in items:
            if e["id"] in covered or e["id"] in seen:
                continue
            seen.add(e["id"])
            rest.append(e)
    for e in entries:
        if e["id"] not in covered and e["id"] not in seen:
            seen.add(e["id"])
            rest.append(e)
    if rest:
        groups.append(("其他平台", sorted(rest, key=sort_key, reverse=True)))
    return groups


def overview(entries: list[dict]) -> str:
    by_cat = Counter(e["category"] for e in entries)
    cards = []
    for slug, title, blurb in CATEGORIES:
        n = by_cat.get(slug, 0)
        cards.append(f"-   **[{title}](proxies/{slug}.md)** — {blurb} **{n} 个项目**")
    total = len(entries)
    latest = sorted(entries, key=sort_key, reverse=True)[:3]
    latest_txt = "、".join(f"{e['name']} {e.get('version') or ''}".strip() for e in latest)
    return f"""---
title: 代理工具集合
description: {total} 个代理客户端、路由器插件、代理核心、规则集与订阅工具目录。
---

# 代理工具集合

*{total} 个项目，按 11 个分类整理。每页按平台分 tab，卡片给出项目、简介与版本；页脚可翻上一篇 / 下一篇。*

<div class="proxy-live-bar" data-live="bar" data-overview="1">
<span class="proxy-live-bar__status">分类页的版本数据由浏览器实时读取 GitHub</span>
</div>

!!! abstract "这一片怎么逛"

    - **先选分类**：桌面、Android、Apple、路由器、核心、规则……一共 11 页。
    - **再选平台**：每页顶部是平台 tab（Windows / macOS / Linux / iOS …），点开就是该平台的项目卡片。
    - **要看版本**：每页末尾有「版本一览」表，列出核心、版本、更新日期与许可证。
    - **要找名字**：用站内搜索，或看[项目名称索引](../proxies-index/)。

## 分类

<div class="grid cards" markdown>

{chr(10).join(cards)}

</div>

!!! tip "最近更新"

    {latest_txt}。

!!! note "收录口径"

    只收公开可查的项目主页 / 仓库，条目按分类去重；已归档或停更的项目仍保留，并在卡片上标注状态。收录不代表推荐，客户端请自行核对发布来源。

<span class="proxy-stat" data-projects="{total}"></span>
"""


def category_page(slug: str, title: str, blurb: str, entries: list[dict],
                  all_entries: list[dict] | None = None,
                  titles: dict[str, str] | None = None) -> str:
    entries = sorted(entries, key=sort_key, reverse=True)
    groups = tab_groups(entries, ALLOWED.get(slug))
    plat_counts = Counter({p: len(v) for p, v in groups})
    fam = Counter(e.get("family") or "未标注" for e in entries)

    def grid(items):
        body = "\n\n".join(card(e) for e in items)
        return f'<div class="grid cards" markdown>\n\n{body}\n\n</div>'

    cross_count = 0
    if len(groups) == 1:
        tabs = [grid(groups[0][1])]
    else:
        tabs = []
        for plat, items in groups:
            if plat == "其他平台":
                label = "其他适配" if slug == "rules" else "其他平台"
            else:
                label = f"{TAB_PREFIX.get(slug, '')}{plat}"
            tabs.append(f'=== "{label} · {len(items)}"\n\n{indent(grid(items))}')
        # 跨分类客户端（FlClash 这类主分类在别处、但本平台也有安装包的）
        if slug in CROSS_PLATFORMS:
            plats = set(CROSS_PLATFORMS[slug])
            cross = [
                e for e in (all_entries or [])
                if e["category"] != slug
                and e["category"] in CLIENT_CATS
                and plats & set(e.get("platforms") or [])
            ]
            if cross:
                cats: list[str] = []
                for e in cross:
                    if e["category"] not in cats:
                        cats.append(e["category"])
                names = "、".join(f"「{(titles or {}).get(c, c)}」" for c in cats)
                plat_txt_cross = " / ".join(CROSS_PLATFORMS[slug])
                lead = (
                    f"*下面 {len(cross)} 个项目收录在{names}分类，同时提供 {plat_txt_cross} 安装包；"
                    "点名字进详情页看下载与版本。*"
                )
                body = lead + "\n\n" + grid(sorted(cross, key=sort_key, reverse=True))
                tabs.append(f'=== "跨平台 · {len(cross)}"\n\n{indent(body)}')
                cross_count = len(cross)

    tips = []
    for f, _n in fam.most_common(4):
        if _n < 2:
            continue
        sample = [e["name"] for e in sorted(entries, key=sort_key, reverse=True) if (e.get("family") or "未标注") == f][:3]
        tips.append(f"- **{f}（{_n} 个，按更新排序）**：{'、'.join(sample)}")
    tip_block = "\n".join(tips) if tips else "- 条目不多，直接看下面的卡片即可。"

    rows = []
    for e in sorted(entries, key=lambda x: x["name"].lower()):
        name = e["name"]
        status = e.get("status") or ""
        label = f"[{name}](d/{e['id']}.md)" + (f"（{status}）" if status and status != "公开仓库" else "")
        slug = github_repo(e)
        if slug:
            def cell(field: str) -> str:
                return f'<span data-live="cell" data-repo="{slug}" data-field="{field}">读取中…</span>'
            ver, day, lic = cell("version"), cell("date"), cell("license")
        else:
            ver, day, lic = e.get("version") or "—", e.get("release_date") or "—", e.get("license") or "—"
        rows.append(
            "| " + " | ".join([
                label,
                " / ".join(e.get("platforms") or ["—"]),
                e.get("family") or "—",
                ver,
                day,
                lic,
            ]) + " |"
        )

    latest = entries[0] if entries else None
    latest_txt = f"{latest['name']} {latest.get('version') or ''}（{latest.get('release_date') or '日期未标注'}）" if latest else "—"
    plat_txt = " · ".join(f"{p} {n}" for p, n in plat_counts.most_common())
    fam_txt = " · ".join(f"{f} {n}" for f, n in fam.most_common(5) if f)

    return f"""---
title: {title}
description: {blurb} 共 {len(entries)} 个项目。
---

# {title}

*{blurb}共 **{len(entries)}** 个项目，按平台分成 {len(groups) + (1 if cross_count else 0)} 个 tab。*

<div class="proxy-live-bar" data-live="bar">
<span class="proxy-live-bar__status">正在从 GitHub 读取 {len(entries)} 个项目的最新版本…</span>
<button type="button" class="proxy-live-bar__refresh">刷新</button>
</div>

!!! abstract "速览"

    - **平台分布**：{plat_txt}
    - **核心 / 生态**：{fam_txt}
    - **版本数据**：卡片与下方「版本一览」由浏览器现场读取 GitHub，页首状态条可手动刷新

!!! tip "按核心找"

{indent(tip_block, 4)}

{chr(10).join(tabs)}

## 版本一览

| 项目 | 平台 | 核心 | 版本 | 更新 | 许可 |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(rows)}

!!! note "收录口径"

    版本、更新日期与许可证由浏览器实时读取自 GitHub（不是构建时快照），卡片与表格里的「读取中…」读完后会替换成上游真实值；已归档项目保留供查找。非 GitHub 项目（如 App Store 上架）显示目录收录信息。

<span class="proxy-stat" data-projects="{len(entries)}"></span>
"""


PKG_ORDER = ["Windows", "macOS", "Linux", "Android", "iOS", "压缩包", "其他"]


def pkg_group(filename: str) -> str:
    n = (filename or "").lower()
    if n.endswith((".exe", ".msi", ".msix", ".appx")):
        return "Windows"
    if n.endswith((".dmg", ".pkg")):
        return "macOS"
    if n.endswith((".deb", ".rpm", ".appimage", ".snap", ".flatpak")) or n.endswith(
        (".tar.gz", ".tar.xz", ".tar.zst", ".tgz")
    ):
        return "Linux"
    if n.endswith(".apk"):
        return "Android"
    if n.endswith(".ipa"):
        return "iOS"
    if n.endswith((".zip", ".7z", ".tar", ".gz")):
        return "压缩包"
    return "其他"


def fmt_size(n) -> str:
    if not n:
        return "—"
    if n >= 1024 * 1024:
        return f"{n / 1048576:.1f} MB"
    if n >= 1024:
        return f"{round(n / 1024)} KB"
    return f"{n} B"


def detail_page(e: dict, slug: str, cat_title: str) -> str:
    name = e["name"]
    desc = (e.get("desc") or "").strip()
    ghd = GITHUB.get(e["id"]) or {}
    repos = ghd.get("repo") or {}
    rels = ghd.get("releases") or []
    rel = rels[0] if rels else {}

    files, seen = [], set()
    for a in rel.get("assets") or []:
        u = a.get("url")
        if not u or u in seen:
            continue
        seen.add(u)
        files.append({"name": a.get("name") or "", "url": u, "size": a.get("size")})
    if not files:
        for f in e.get("published_files") or []:
            u = f.get("url")
            if not u or u in seen:
                continue
            seen.add(u)
            files.append({"name": f.get("name") or "", "url": u, "size": None})

    NOISE = (".sig", ".sha256", ".sha512", ".asc", ".json", ".yml", ".yaml", ".txt", ".blockmap", ".pem", ".md5")
    useful = [f for f in files if not f["name"].lower().endswith(NOISE)]
    if useful:
        files = useful

    groups = defaultdict(list)
    for f in files:
        groups[pkg_group(f["name"])].append(f)
    order = [p for p in PKG_ORDER if p in groups]
    has_size = any(f.get("size") for f in files)

    def rows(items):
        out = []
        for f in items:
            cells = [f"`{f['name']}`"]
            if has_size:
                cells.append(fmt_size(f.get("size")))
            cells.append(f"[下载]({f['url']}) · [镜像](https://ghfast.top/{f['url']})")
            out.append("| " + " | ".join(cells) + " |")
        return "\n".join(out)

    header = "| 文件 | 大小 | 下载 |" if has_size else "| 文件 | 下载 |"
    sep = "| --- | --- | --- |" if has_size else "| --- | --- |"

    if len(order) > 1:
        blocks = []
        for p in order:
            blocks.append(f'=== "{p} · {len(groups[p])}"\n\n    {header}\n    {sep}\n' + indent(rows(groups[p])))
        dl = "\n\n".join(blocks)
    elif order:
        dl = f"{header}\n{sep}\n" + rows(groups[order[0]])
    else:
        dl = '!!! note "上游暂未提供安装包"\n\n    目录收录信息里没有该项目公开的发布包；可到项目发布页或官网查看。'

    static_dl = dl

    repo_name = repos.get("full_name") or github_repo(e)

    def live_span(field: str, placeholder: str = "读取中…") -> str:
        return (f'<span data-live="detail" data-repo="{repo_name}"'
                f' data-field="{field}">{placeholder}</span>')

    if repo_name:
        head = " · ".join(b for b in [
            f"**{e['family']}**" if e.get("family") else "",
            live_span("version"),
            live_span("date"),
            live_span("license"),
        ] if b)
        facts = (
            '<p class="proxy-live-facts">'
            + live_span("stars", "★ 读取中…")
            + " · 最近提交 " + live_span("pushed")
            + " · " + live_span("archived")
            + "</p>"
        )
        downloads = (
            f'<div class="proxy-pkgs" data-live="pkg" data-repo="{repo_name}">\n'
            '<p class="proxy-pkgs__status">正在从 GitHub 读取最新发布与安装包…</p>\n'
            "</div>"
        )
    else:
        version = rel.get("tag") or e.get("version")
        date = str(rel.get("published_at") or e.get("release_date") or "")[:10]
        head = " · ".join(f"**{x}**" if i == 0 else x for i, x in enumerate(
            [b for b in [e.get("family"), version, date, e.get("license")] if b]))
        facts = ""
        downloads = static_dl

    def cell(field: str, static: str = "—") -> str:
        """详情页表格里的实时单元格：先用目录值兜底，浏览器打开后换成 GitHub 现值。"""
        return (f'<span data-live="cell-detail" data-repo="{repo_name}"'
                f' data-field="{field}">{static}</span>')

    info = []
    if e.get("repository"):
        repo = e["repository"].replace("https://github.com/", "").rstrip("/")
        info.append(f"| 仓库 | [{repo}]({e['repository']}) |")
    if repo_name:
        home_static = (e.get("homepage") or "").split("//")[-1].rstrip("/") or "—"
        info.append(f"| 官网 | {cell('homepage', home_static)} |")
        info.append(f"| 发布页 | [打开发布页](https://github.com/{repo_name}/releases) |")
        info.append(f"| 发布者 | {cell('rel_author', '—')} |")
        info.append(f"| 发布目标 | {cell('rel_target', '—')} |")
        info.append(f"| 作者 / 组织 | {cell('owner_link', repo_name.split('/')[0])} |")
        info.append(f"| 作者类型 | {cell('owner_type', '—')} |")
        info.append(f"| 作者主页 | {cell('owner_blog', '—')} |")
        info.append(f"| 作者关注者 | {cell('owner_followers', '—')} |")
        info.append(f"| 语言 | {cell('language', e.get('language') or '—')} |")
        info.append(f"| 许可证 | {cell('license', e.get('license') or '—')} |")
        info.append(f"| 仓库体积 | {cell('size', '—')} |")
        info.append(f"| 星标 | {cell('stars', '—')} |")
        info.append(f"| Fork | {cell('forks', '—')} |")
        info.append(f"| 观察者 | {cell('watchers', '—')} |")
        info.append(f"| 待处理 Issue | {cell('issues', '—')} |")
        info.append(f"| 最近提交 | {cell('pushed', '—')} |")
        info.append(f"| 最后更新 | {cell('updated', '—')} |")
        info.append(f"| 创建时间 | {cell('created', '—')} |")
        info.append(f"| 默认分支 | {cell('branch', '—')} |")
        info.append(f"| 仓库状态 | {cell('archived', e.get('status') or '—')} |")
        info.append(f"| 主题 | {cell('topics', '—')} |")
        info.append(f"| 本次发布下载 | {cell('downloads', '—')} |")
    else:
        if e.get("homepage"):
            info.append(f"| 官网 | [打开官网]({e['homepage']}) |")
        release_link = rel.get("html_url") or e.get("release_url") or e.get("download_url")
        if release_link:
            info.append(f"| 发布页 | [打开发布页]({release_link}) |")
        for key, label in [("maintainer", "维护者"), ("language", "语言"),
                           ("status", "状态"), ("checked_at", "数据核查")]:
            if e.get(key):
                info.append(f"| {label} | {e[key]} |")
        if e.get("license"):
            info.append(f"| 许可证 | {e['license']} |")
    if e.get("platforms"):
        info.append(f"| 支持平台 | {' / '.join(e['platforms'])} |")
    if e.get("aliases"):
        info.append(f"| 别名 | {'、'.join(e['aliases'])} |")
    if e.get("source_url"):
        info.append(f"| 项目说明 | [原文]({e['source_url']}) |")

    notes_block = ""
    if repo_name:
        notes_block = (
            "## 更新说明\n\n"
            f'<div class="proxy-notes" data-live="notes" data-repo="{repo_name}">\n'
            '<p class="proxy-notes__status">正在从 GitHub 读取最新发布说明…</p>\n'
            "</div>\n\n"
        )

    related = ""
    links = [x for x in (e.get("related_links") or []) if x.get("url")]
    if links:
        related = "## 相关链接\n\n" + "\n".join(f"- [{x.get('name') or x['url']}]({x['url']})" for x in links) + "\n\n"

    icon = ""
    if e.get("icon"):
        icon = f'<img class="proxy-icon proxy-icon--lg" src="../../../assets{e["icon"]}" alt="" width="56" height="56">\n\n'

    abstract = f'!!! abstract "简介"\n\n{indent(desc, 4)}\n\n' if desc else ""
    if repo_name:
        source_note = "    版本、安装包、许可证与星标由浏览器实时读取自 GitHub，不使用构建时快照；读取失败时以项目主页为准。版权归原作者所有。"
    else:
        source_note = "    该项目不在 GitHub 上，版本与安装包取自目录收录信息，以上游官方页面为准。版权归原作者所有。"

    return f"""---
title: {json.dumps(name, ensure_ascii=False)}
description: {json.dumps((desc or name).replace(chr(10), ' ')[:120], ensure_ascii=False)}
---

[← 返回{cat_title}](../{slug}.md)

# {name}

{icon}{head}

{facts}

{abstract}## 下载与安装包

{downloads}

{notes_block}## 项目信息

| 项目 | 值 |
| --- | --- |
{chr(10).join(info)}

{related}!!! note "数据说明"

{source_note}

[← 返回{cat_title}](../{slug}.md)
"""


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    data = json.loads(DATA.read_text(encoding="utf-8"))
    entries = data["entries"]
    by_cat = defaultdict(list)
    for e in entries:
        by_cat[e["category"]].append(e)

    outputs = {DOCS / "proxies.md": overview(entries)}
    for slug, title, blurb in CATEGORIES:
        outputs[DOCS / "proxies" / f"{slug}.md"] = category_page(
            slug, title, blurb, by_cat[slug], all_entries=entries, titles=CAT_TITLES
        )

    detail_dir = DOCS / "proxies" / "d"
    for e in entries:
        outputs[detail_dir / f"{e['id']}.md"] = detail_page(e, e["category"], CAT_TITLES[e["category"]])

    if detail_dir.exists() and not dry:
        for stale in detail_dir.glob("*.md"):
            if stale not in outputs:
                stale.unlink()

    changed = 0
    for path, text in outputs.items():
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if old == text:
            continue
        changed += 1
        print(f"[proxies] {path.relative_to(ROOT)}: {len(text)} 字节")
        if not dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    print(f"[proxies] {'将更新' if dry else '已更新'} {changed} 个页面")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

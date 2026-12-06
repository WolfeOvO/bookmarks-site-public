#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把外部书签源渲染成 MkDocs 页面（可重复执行）。

源数据（import-src/）：
  xiaoshuai/html/*.html      —— /api/rendered-page/<user>/<page_id> 的 JSON（html_content）
  runningcheese/rc_a.html    —— 奶酪清单（A-I-S-C-M-P-D-K-V-Z 十个分页）
  runningcheese/rc_b_content2.js —— 奶酪资源（历史授权解锁后的 show_content 输出）
  runningcheese/rc_c.html    —— 奶酪学院（占位）
  runningcheese/rc_tree.json —— 奶酪书签专业版 7z 内的 5551 条书签树
"""

from __future__ import annotations

import argparse
from datetime import date
import json
import re
from pathlib import Path
from urllib.parse import quote

from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "import-src"
OUT = ROOT / "docs" / "imported"

FETCH_DATE = date.today().isoformat()
SKIP_HOSTS = ("separator.mayastudios.com",)
SKIP_TITLES = {"", "─────", "----------"}


# ---------------------------------------------------------------- helpers
def norm_text(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").replace("\u200b", "")).strip()
    return s


def quote_text(s: str) -> str:
    """把引号统一成繁体标准："" -> 「」，'' -> 『』（按行内成对匹配）。"""
    s = s.replace("“", "「").replace("”", "」")
    s = s.replace("‘", "『")
    out = []
    open_double = True
    open_single = True
    for i, ch in enumerate(s):
        prev = s[i - 1] if i else ""
        nxt = s[i + 1] if i + 1 < len(s) else ""
        if ch == '"':
            out.append("「" if open_double else "」")
            open_double = not open_double
        elif ch in ("'", "’"):
            if prev.isalnum() and nxt.isalnum():
                out.append("’")  # don't / it's 里的撇号
            else:
                out.append("『" if open_single else "』")
                open_single = not open_single
        else:
            out.append(ch)
    return "".join(out)


def md_title(s: str) -> str:
    s = quote_text(norm_text(s))
    return s.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def md_desc(s: str) -> str:
    s = quote_text(norm_text(s))
    return s.replace("|", "／").replace("\n", " ")


def md_url(u: str) -> str:
    u = (u or "").strip()
    u = u.replace(" ", "%20").replace("<", "%3C").replace(">", "%3E")
    return f"<{u}>"


def good_link(title: str, url: str) -> bool:
    if not url or not url.startswith(("http://", "https://")):
        return False
    if any(h in url for h in SKIP_HOSTS):
        return False
    t = norm_text(title)
    if t in SKIP_TITLES or set(t) <= set("—-─_ "):
        return False
    return True


class Dedup:
    def __init__(self) -> None:
        self.seen: set[str] = set()

    def ok(self, url: str) -> bool:
        key = url.strip().lower().rstrip("/")
        if key in self.seen:
            return False
        self.seen.add(key)
        return True


def bullet(entry: dict, indent: int = 0) -> str:
    pad = "    " * indent
    title = md_title(entry["title"])
    line = f"{pad}- [{title}]({md_url(entry['url'])})"
    desc = norm_text(entry.get("desc", ""))
    if desc and desc != norm_text(entry["title"]):
        line += f" — {md_desc(desc)}"
    return line


# ---------------------------------------------------------------- xiaoshuai
def inline_entries(node: Tag) -> list[dict]:
    """把一段内联内容（p / td / li）拆成条目：<a> 为条目，其后文字为描述，<br> 为条目边界。"""
    entries: list[dict] = []
    cur: dict | None = None
    for child in node.descendants:
        if isinstance(child, Tag) and child.name == "a":
            href = child.get("href", "")
            title = norm_text(child.get_text(" ", strip=True))
            if cur and not cur.get("url"):
                cur["url"] = href
                cur["title"] = title
            else:
                if cur:
                    entries.append(cur)
                cur = {"type": "link", "title": title, "url": href, "desc": ""}
        elif isinstance(child, Tag) and child.name == "br":
            if cur:
                entries.append(cur)
                cur = None
        elif isinstance(child, Tag):
            continue
        elif isinstance(child, str) and cur is not None:
            if getattr(child, "parent", None) is not None and child.parent.name == "a":
                continue  # 链接自身的文字不算描述
            cur["desc"] += child
    if cur:
        entries.append(cur)
    out = []
    for e in entries:
        desc = norm_text(e.get("desc", ""))
        desc = re.sub(r"^[\s✅❌⭐👍]+", "", desc)
        desc = re.sub(r"[\s✅❌⭐]+$", "", desc)
        if (desc.startswith("【") and desc.endswith("】")) or (desc.startswith("（") and desc.endswith("）")):
            desc = desc[1:-1].strip()
        if not e.get("title"):
            continue
        if norm_text(desc) == norm_text(e["title"]):
            desc = ""
        out.append({"type": "link", "title": e["title"], "url": e.get("url", ""), "desc": desc})
    return out


def parse_xs_page(html: str) -> list[dict]:
    """解析小帅书签页：details.indent-level-N / ul > li > a / p 内联链接。"""
    soup = BeautifulSoup(html, "lxml")
    root = None
    for div in soup.find_all("div", class_="content"):
        if div.find("details"):
            root = div
            break
    if root is None:
        root = soup.body or soup

    def walk(node: Tag) -> list[dict]:
        items: list[dict] = []
        container = node.find("div", class_="content-container", recursive=False) or node
        for child in container.find_all(["details", "ul", "p"], recursive=False):
            if child.name == "details":
                span = child.find("span", class_="clickable-title")
                title = norm_text(span.get_text(" ", strip=True) if span else "")
                items.append({"type": "folder", "title": title, "children": walk(child)})
            elif child.name == "ul":
                for li in child.find_all("li", recursive=False):
                    entries = inline_entries(li)
                    entries = [e for e in entries if good_link(e["title"], e["url"])]
                    if not entries:
                        continue
                    first = entries[0]
                    extras = [f"[{md_title(e['title'])}]({md_url(e['url'])})" for e in entries[1:]]
                    items.append(
                        {
                            "type": "link",
                            "title": first["title"],
                            "url": first["url"],
                            "desc": " ｜ ".join([first["desc"]] + extras).strip(" ｜"),
                        }
                    )
            else:
                for e in inline_entries(child):
                    if good_link(e["title"], e["url"]):
                        items.append(e)
        return items

    return walk(root)


def render_xs(items: list[dict], dedup: Dedup, depth: int = 0) -> tuple[list[str], int]:
    out: list[str] = []
    count = 0
    for it in items:
        if it["type"] == "link":
            if not good_link(it["title"], it["url"]) or not dedup.ok(it["url"]):
                continue
            out.append(bullet(it, 0 if depth <= 2 else depth - 2))
            count += 1
        else:
            sub, n = render_xs(it["children"], dedup, depth + 1)
            if n:
                title = md_title(it["title"])
                if depth == 0:
                    out.append(f"\n### {title}（{n}）\n")
                elif depth == 1:
                    out.append(f"\n#### {title}（{n}）\n")
                else:
                    out.append(f"{'    ' * (depth - 2)}- **{title}（{n}）**")
                out.extend(sub)
                count += n
    return out, count


XS_USERS = [
    ("skyi", "Rainsky 书签", "小帅 · Rainsky书签", "https://xiaoshuai.site/skyi"),
    ("xiaoshuai", "储物间", "小帅 · 小帅同学的储物间", "https://xiaoshuai.site/xiaoshuai"),
    ("xiyue", "喜岳", "小帅 · 喜岳的神器口袋", "https://xiaoshuai.site/xiyue"),
    ("qibaoay", "七宝", "小帅 · 七宝 AI 合集", "https://xiaoshuai.site/qibaoay"),
    ("xiaojiwo", "小鸡窝", "小帅 · 小鸡窝", "https://xiaoshuai.site/xiaojiwo"),
    ("lu", "路哥", "小帅 · 路哥资源库", "https://xiaoshuai.site/lu"),
    ("gongzimo", "公子墨", "小帅 · 公子墨", "https://xiaoshuai.site/gongzimo"),
]


def build_xiaoshuai(users=None) -> list[str]:
    OUT.mkdir(parents=True, exist_ok=True)
    pages_out = []
    for user, short, title, homepage in XS_USERS:
        if users is not None and user not in users:
            continue
        pages = json.loads((SRC / "xiaoshuai" / f"pages_{user}.json").read_text())
        bms = [p for p in pages if p.get("page_type") == "bookmark"]
        dedup = Dedup()
        body: list[str] = []
        total = 0
        for p in bms:
            f = SRC / "xiaoshuai" / "html" / f"{user}__{p['page_id']}.html"
            if not f.exists():
                continue
            data = json.loads(f.read_text())
            items = parse_xs_page(data["html_content"])
            chunk, n = render_xs(items, dedup)
            if not n:
                continue
            total += n
            if len(bms) > 1:
                body.append(f"\n## {md_title(p['title'])}（{n}）\n")
            body.extend(chunk)
        slug = f"xs-{user}"
        fm_title = title
        text = "\n".join(
            [
                "---",
                f'title: "{fm_title}"',
                f'description: "源自 {homepage.replace("https://", "")} 的公开书签，去重后 {total} 条"',
                "---",
                "",
                f"# {md_title(title)}",
                "",
                f"*来源：[{homepage.replace('https://', '')}]({homepage}) · 抓取于 {FETCH_DATE} · 去重后 {total} 条*",
                "",
                '!!! info "「来源与说明」"',
                "    本页由原站公开书签数据抓取导入，分类与标题保持原样，仅做同页去重、格式统一与引号规范化；未逐条复核可达性。",
                "",
                *body,
                "",
            ]
        )
        (OUT / f"{slug}.md").write_text(text)
        pages_out.append((slug, title, total))
        print(f"[xiaoshuai] {user}: {total} 条 -> {slug}.md")
    return pages_out


# ---------------------------------------------------------------- runningcheese
def rc_sections(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    group = soup.find("div", class_="tab-group")
    if group is None:
        return []
    sections = []
    for sec in group.find_all("section", recursive=False):
        sections.append(
            {
                "title": norm_text(sec.get("title") or sec.get("id") or ""),
                "text": norm_text(sec.get_text(" ", strip=True))[:0],
                "subs": [
                    {"title": norm_text(s.get("title") or ""), "node": s}
                    for s in sec.find_all("section")
                ],
                "node": sec,
            }
        )
    return sections


def cell_md(td: Tag) -> str:
    """把一个单元格渲染成行内 Markdown：保留站外链接，去掉站内跳转与图标。"""
    parts: list[str] = []
    for node in td.children:
        if isinstance(node, Tag):
            if node.name == "a":
                href = node.get("href", "")
                text = norm_text(node.get_text(" ", strip=True))
                if not text:
                    continue
                if href.startswith("http") and "runningcheese.com" not in href:
                    parts.append(f"[{md_title(text)}]({md_url(href)})")
                else:
                    parts.append(md_title(text))
            elif node.name == "img":
                continue
            elif node.name == "br":
                parts.append(" ")
            else:
                parts.append(cell_md(node))
        elif isinstance(node, str):
            parts.append(quote_text(norm_text(node)))
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def table_entries(node: Tag) -> list[dict]:
    entries = []
    for tr in node.find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue
        link = tds[0].find("a", href=True)
        desc_td = 1
        if link is None or not link.get("href", "").startswith("http") or "runningcheese.com" in link.get("href", ""):
            # 少数表格主链接在第二列
            if len(tds) > 1:
                link = tds[1].find("a", href=True)
                desc_td = 0
            if link is None:
                continue
        url = link.get("href", "")
        if "runningcheese.com" in url:
            continue
        title = norm_text(link.get_text(" ", strip=True)) or norm_text(tds[0].get_text(" ", strip=True))
        desc = cell_md(tds[desc_td]) if len(tds) > desc_td else ""
        # 「专题搜索」这类表格的链接文字本身就是 URL（📍 名称在另一列），直接当标题会渲染成
        # `- [https://…](https://…) — 📖 问答搜索`。改成用另一列的文字当标题，丢掉「地址：…」尾巴。
        if re.match(r"^https?://", title or ""):
            other = tds[1 - desc_td] if len(tds) > 1 else None
            alt = norm_text(other.get_text(" ", strip=True)) if other is not None else ""
            alt = re.sub(r"^[📖📚🔗✅⭐👍📥📌]\s*", "", alt)
            alt = re.sub(r"\s*地址[:：].*$", "", alt).strip()
            alt = re.sub(r"[\s，,、;；:：]+$", "", alt)
            if alt and not re.match(r"^https?://", alt):
                title, desc = alt, ""
        if not good_link(title, url):
            continue
        entries.append({"type": "link", "title": title, "url": url, "desc": desc})
    return entries


def build_rc_list() -> tuple[str, int]:
    html = (SRC / "runningcheese" / "rc_a.html").read_text()
    sections = rc_sections(html)
    dedup = Dedup()
    body: list[str] = []
    total = 0
    for sec in sections:
        subs = sec["subs"]
        sec_lines: list[str] = []
        sec_count = 0
        if subs:
            for sub in subs:
                entries = [e for e in table_entries(sub["node"]) if dedup.ok(e["url"])]
                if not entries:
                    continue
                sec_lines.append(f"\n### {md_title(sub['title'])}（{len(entries)}）\n")
                sec_lines.extend(bullet(e) for e in entries)
                sec_count += len(entries)
        else:
            entries = [e for e in table_entries(sec["node"]) if dedup.ok(e["url"])]
            if entries:
                sec_lines.extend(bullet(e) for e in entries)
                sec_count += len(entries)
        if sec_count:
            body.append(f"\n## {md_title(sec['title'])}（{sec_count}）\n")
            body.extend(sec_lines)
            total += sec_count
    slug = "rc-list"
    text = "\n".join(
        [
            "---",
            'title: "奶酪清单 A"',
            f'description: "奔跑中的奶酪「奶酪清单」十个分页，去重后 {total} 条"',
            "---",
            "",
            "# 奶酪清单 A",
            "",
            f"*来源：[runningcheese.com/a](https://www.runningcheese.com/a) · 抓取于 {FETCH_DATE} · 去重后 {total} 条*",
            "",
            '!!! info "「来源与说明」"',
            "    原站「奶酪清单」按 A-人工智能、I-网上冲浪、S-高效搜索、C-电脑生产、M-Mac生产 等十个分页组织，本页合并为一页并保留原有分节与二级分页；原站站内跳转链接已剔除。",
            "",
            *body,
            "",
        ]
    )
    (OUT / f"{slug}.md").write_text(text)
    print(f"[runningcheese] 清单: {total} 条 -> {slug}.md")
    return slug, total


def build_rc_resources() -> tuple[str, int]:
    raw = (SRC / "runningcheese" / "rc_b_content2.js").read_text()
    html = raw[raw.find("`") + 1 : raw.rfind("`")]
    sections = rc_sections(html)
    dedup = Dedup()
    body: list[str] = []
    total = 0
    for sec in sections:
        entries = [e for e in table_entries(sec["node"]) if dedup.ok(e["url"])]
        if not entries:
            continue
        body.append(f"\n## {md_title(sec['title'])}（{len(entries)}）\n")
        body.extend(bullet(e) for e in entries)
        total += len(entries)
    slug = "rc-resources"
    text = "\n".join(
        [
            "---",
            'title: "奶酪资源 B"',
            f'description: "奔跑中的奶酪「奶酪资源」清单（验证码已解锁），{total} 条"',
            "---",
            "",
            "# 奶酪资源 B",
            "",
            f"*来源：[runningcheese.com/b](https://www.runningcheese.com/b) · 抓取于 {FETCH_DATE} · {total} 条*",
            "",
            '!!! info "「来源与说明」"',
            "    原页内容由验证码解锁后读取（验证码由站方公开于公众号，用户已提供）。此处保留原有的 I / A / S / C / M / D 等分节，站内跳转与验证码框已剔除。",
            "",
            *body,
            "",
        ]
    )
    (OUT / f"{slug}.md").write_text(text)
    print(f"[runningcheese] 资源: {total} 条 -> {slug}.md")
    return slug, total


def build_rc_college() -> str:
    """Keep subject directories and every table column, not just link cells."""
    from markdownify import markdownify
    from urllib.parse import urljoin
    slug = 'rc-college'
    source_url = 'https://www.runningcheese.com/c'
    soup = BeautifulSoup((SRC / 'runningcheese' / 'rc_c.html').read_text(), 'lxml')
    article = soup.select_one('.article-content') or soup.find('article') or soup
    group = article.select_one('.tab-group')
    sections = group.find_all('section', recursive=False) if group else [article]
    if not sections or not any(s.get_text(strip=True) for s in sections):
        raise ValueError('College source has no subject content; retain previous page')
    body = []
    urls = set()
    for section in sections:
        clone = BeautifulSoup(str(section), 'lxml')
        for bad in clone.select('script,style,form,iframe,button,noscript'):
            bad.decompose()
        for anchor in clone.select('a[href]'):
            absolute = urljoin(source_url, anchor['href'])
            if absolute.startswith(('https://', 'http://')):
                anchor['href'] = absolute
                urls.add(absolute)
            else:
                anchor.unwrap()
        for image in clone.select('img[src]'):
            image['src'] = urljoin(source_url, image['src'])
        if group:
            body.extend(['## ' + md_title(section.get('title') or section.get('id') or ''), ''])
        body.extend([markdownify(str(clone), heading_style='ATX', bullets='-').strip(), ''])
    text = '\n'.join([
        '---', 'title: "奶酪学院 C"',
        f'description: "奶酪学院的学科目录、原表格与课程入口，{len(urls)} 条来源链接"',
        '---', '', '# 奶酪学院 C', '',
        f'*来源：[runningcheese.com/c]({source_url}) · 抓取于 {FETCH_DATE} · {len(urls)} 条*',
        '', *body, '',
    ])
    (OUT / f'{slug}.md').write_text(text)
    print(f'[runningcheese] 学院: {len(sections)} 分区 / {len(urls)} 链接 -> {slug}.md')
    return slug


def build_rc_search() -> tuple[str, int]:
    html = (SRC / "runningcheese" / "rc_search-engines.html").read_text()
    sections = rc_sections(html)
    dedup = Dedup()
    body: list[str] = []
    total = 0
    for sec in sections:
        entries = [e for e in table_entries(sec["node"]) if dedup.ok(e["url"])]
        if not entries:
            continue
        body.append(f"\n## {md_title(sec['title'])}（{len(entries)}）\n")
        body.extend(bullet(e) for e in entries)
        total += len(entries)
    slug = "rc-search"
    text = "\n".join(
        [
            "---",
            'title: "奶酪搜索集锦"',
            f'description: "奔跑中的奶酪《搜索引擎合集》五个分页，去重后 {total} 条"',
            "---",
            "",
            "# 奶酪搜索集锦",
            "",
            f"*来源：[runningcheese.com/search-engines](https://www.runningcheese.com/search-engines) · 抓取于 {FETCH_DATE} · {total} 条*",
            "",
            '!!! info "「来源与说明」"',
            "    原页按「1、通用搜索 / 2、聚合搜索 / 3、特色搜索 / 4、垂直搜索 / 5、专题搜索」五个标签组织，本页保留全部分节与条目；原站站内跳转已剔除。",
            "",
            *body,
            "",
        ]
    )
    (OUT / f"{slug}.md").write_text(text)
    print(f"[runningcheese] 搜索集锦: {total} 条 -> {slug}.md")
    return slug, total


def build_rc_search_old() -> tuple[str, int]:
    soup = BeautifulSoup((SRC / "runningcheese" / "rc_cn_s02.html").read_text(), "lxml")
    dedup = Dedup()
    body: list[str] = []
    total = 0
    for h2 in soup.find_all("h2"):
        title = norm_text(h2.get_text(" ", strip=True))
        if not re.match(r"^[1-9]、", title):
            continue
        entries: list[dict] = []
        node = h2.find_next_sibling()
        while node is not None and node.name != "h2":
            entries.extend(table_entries(node))
            node = node.find_next_sibling()
        entries = [e for e in entries if dedup.ok(e["url"])]
        for e in entries:
            if re.search(r"/s4[12]/?(?:#.*)?$", e["url"]):
                e["desc"] = ((e.get("desc") or "") + " 旧站已下线（HTTP 404）").strip()
        if not entries:
            continue
        body.append(f"\n## {md_title(title)}（{len(entries)}）\n")
        body.extend(bullet(e) for e in entries)
        total += len(entries)
    slug = "rc-search-s02"
    text = "\n".join(
        [
            "---",
            'title: "奶酪搜索集锦 · 旧版 S02"',
            f'description: "奔跑中的奶酪旧站 /s02「搜索引擎」页面，{total} 条"',
            "---",
            "",
            "# 奶酪搜索集锦 · 旧版 S02",
            "",
            f"*来源：[runningcheese.cn/s02](https://www.runningcheese.cn/s02) · 最后更新 2023-11-20 · 抓取于 {FETCH_DATE} · {total} 条*",
            "",
            '!!! info "「来源与说明」"',
            "    这是新版《搜索引擎合集》里每个分页「详细」按钮所指向的旧站页面（runningcheese.cn/s02），保留其独立的 1-5 分节与条目，便于对照新旧两版。",
            "",
            *body,
            "",
        ]
    )
    (OUT / f"{slug}.md").write_text(text)
    print(f"[runningcheese] 旧版 S02: {total} 条 -> {slug}.md")
    return slug, total


def build_rc_search_topics() -> tuple[str, int]:
    """「专题搜索」条目背后指向的旧站详情页（runningcheese.cn/sNN），逐页抓表格。"""
    slugs = ["07", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "27",
             "31", "32", "33", "34", "35", "36", "39", "40"]
    slugs = sorted(set(slugs) | {p.stem[1:] for p in (SRC / 'runningcheese' / 'cn').glob('s[0-9][0-9].html')})
    dedup = Dedup()
    body: list[str] = []
    total = 0
    used = []
    for slug in slugs:
        f = SRC / "runningcheese" / "cn" / f"s{slug}.html"
        if not f.exists():
            continue
        soup = BeautifulSoup(f.read_text(), "lxml")
        art = soup.find("article") or soup.body
        if art is None:
            continue
        title = norm_text((soup.title.get_text(strip=True) if soup.title else f"s{slug}").split(" - ")[0])
        sec_lines: list[str] = []
        sec_total = 0
        for h2 in art.find_all("h2"):
            h2t = norm_text(h2.get_text(" ", strip=True))
            if h2t in ("目录", "导读", "0、目录") or not h2t:
                continue
            entries: list[dict] = []
            node = h2.find_next_sibling()
            while node is not None and node.name != "h2":
                entries.extend(table_entries(node))
                node = node.find_next_sibling()
            entries = [e for e in entries if dedup.ok(e["url"])]
            if not entries:
                continue
            sec_lines.append(f"\n### {md_title(h2t)}（{len(entries)}）\n")
            sec_lines.extend(bullet(e) for e in entries)
            sec_total += len(entries)
        if not sec_total:
            continue
        body.append(f"\n## {md_title(title)}（{sec_total}）\n")
        body.extend(sec_lines)
        total += sec_total
        used.append(f"[s{slug}](https://www.runningcheese.cn/s{slug})")
    slug = "rc-search-topics"
    text = "\n".join(
        [
            "---",
            'title: "奶酪搜索集锦 · 专题详情"',
            f'description: "专题搜索各条目背后的 {len(used)} 个旧站详情页，去重后 {total} 条"',
            "---",
            "",
            "# 奶酪搜索集锦 · 专题详情",
            "",
            f"*来源：{' · '.join(used)} · 抓取于 {FETCH_DATE} · 去重后 {total} 条*",
            "",
            '!!! info "「来源与说明」"',
            "    「专题搜索」分页里每个条目其实都指向一个独立详情页（以图搜图、问答/百科/BT/音乐/影视/网盘/软件/电子书/游戏/图标/Logo/图库/素材/字体/壁纸/音乐素材/视频素材）。本页把这些页面各自的表格内容全部抓下来，按原页分节；跨页重复链接只在首次出现时收录。",
            "",
            "    「办公搜索」(s41) 与「PPT 搜索」(s42) 在旧站已下线（HTTP 404），无可抓内容；「Z-library」(s21) 与「聚合搜索」(s07) 是教程型页面、没有条目表格。",
            "",
            *body,
            "",
        ]
    )
    (OUT / f"{slug}.md").write_text(text)
    print(f"[runningcheese] 搜索专题详情: {total} 条 -> {slug}.md")
    return slug, total


RC_SLUGS = {
    "产品运营": "product",
    "新闻资讯": "news",
    "资源搜索": "search",
    "在线工具": "tools",
    "在线办公": "office",
    "哲学心理": "philosophy",
    "社会科学": "social",
    "英语学习": "english",
    "自然科学": "science",
    "科技数码": "tech",
    "软件开发": "dev",
    "平面设计": "design",
    "电影艺术": "film",
    "音乐视频": "music",
    "娱乐休闲": "fun",
    "文学知识": "literature",
    "生活频道": "life",
}


def count_links(items: list[dict]) -> int:
    n = 0
    for it in items:
        if it["type"] == "link":
            n += 1
        else:
            n += count_links(it["children"])
    return n


def render_tree(items: list[dict], dedup: Dedup, depth: int = 0) -> tuple[list[str], int]:
    out: list[str] = []
    n = 0
    for it in items:
        if it["type"] == "link":
            if not good_link(it["title"], it["url"]) or not dedup.ok(it["url"]):
                continue
            out.append(bullet(it, 0 if depth <= 2 else depth - 2))
            n += 1
        else:
            sub, c = render_tree(it["children"], dedup, depth + 1)
            if not c:
                continue
            title = md_title(it["title"])
            if depth == 0:
                out.append(f"\n### {title}（{c}）\n")
            elif depth == 1:
                out.append(f"\n#### {title}（{c}）\n")
            else:
                out.append(f"{'    ' * (depth - 2)}- **{title}（{c}）**")
            out.extend(sub)
            n += c
    return out, n


def build_rc_bookmarks() -> list[tuple[str, str, int]]:
    tree = json.loads((SRC / "runningcheese" / "rc_tree.json").read_text())
    roots = tree[0]["children"] if tree and tree[0]["type"] == "folder" else tree
    pages = []
    for idx, folder in enumerate(roots, 1):
        name = folder["title"]
        slug = f"rc-bm-{RC_SLUGS.get(name, 'misc-' + str(idx))}"
        dedup = Dedup()
        body, total = render_tree(folder["children"], dedup)
        text = "\n".join(
            [
                "---",
                f'title: "奶酪书签 · {name}"',
                f'description: "RunningCheese 完整书签 / {name}，去重后 {total} 条"',
                "---",
                "",
                f"# 奶酪书签 · {name}",
                "",
                f"*来源：使用者自行授权提供的 RunningCheese 离线书签 · 导入于 {FETCH_DATE} · 去重后 {total} 条*",
                "",
                *body,
                "",
            ]
        )
        (OUT / f"{slug}.md").write_text(text)
        pages.append((slug, name, total))
        print(f"[runningcheese] 书签 {name}: {total} 条 -> {slug}.md")
    return pages


def generate(source_dir=SRC, output_dir=OUT, crawl_date=None, outputs=None):
    """Render selected verified inputs without deleting unrelated/manual pages.

    The refresh coordinator invokes this only for successfully refreshed groups;
    failed groups retain their exact existing Markdown and original crawl dates.
    """
    global SRC, OUT, FETCH_DATE
    previous = SRC, OUT, FETCH_DATE
    SRC, OUT = Path(source_dir), Path(output_dir)
    FETCH_DATE = date.fromisoformat(crawl_date or date.today().isoformat()).isoformat()
    OUT.mkdir(parents=True, exist_ok=True)
    selected = set(outputs) if outputs is not None else None
    try:
        users = [u[0] for u in XS_USERS if selected is None or f'xs-{u[0]}.md' in selected]
        if users:
            build_xiaoshuai(users)
        for name, builder in [('rc-list.md', build_rc_list),
                              ('rc-resources.md', build_rc_resources),
                              ('rc-search.md', build_rc_search),
                              ('rc-search-s02.md', build_rc_search_old),
                              ('rc-search-topics.md', build_rc_search_topics),
                              ('rc-college.md', build_rc_college)]:
            if selected is None or name in selected:
                builder()
        if selected is None or any(n.startswith('rc-bm-') for n in selected):
            build_rc_bookmarks()
        # Source supplements are derived from the same verified raw inputs.
        # A refresh must not overwrite restored categories/notes/extra links.
        import importlib.util
        helper_spec = importlib.util.spec_from_file_location('raw_import_supplement', ROOT/'scripts/import_supplement.py')
        helper = importlib.util.module_from_spec(helper_spec)
        helper_spec.loader.exec_module(helper)
        for page in sorted(OUT.glob('*.md')):
            if selected is None or page.name in selected:
                page.write_text(helper.supplement('imported/'+page.name, page.read_text(), SRC))
    finally:
        SRC, OUT, FETCH_DATE = previous


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=SRC)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    parser.add_argument('--crawl-date', help='ISO date of successfully verified inputs')
    args = parser.parse_args()
    generate(args.source_dir, args.output_dir, args.crawl_date)

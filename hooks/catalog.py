#!/usr/bin/env python3
"""MkDocs hook: render the proxy catalog into the pages that ask for it.

The proxy catalog stays a single source of truth (`data/proxy_catalog.json`).
Cards are rendered to static HTML at build time so the page works without JS, is searchable,
and has no hydration step; the browser script only filters them and fills the detail panel
with data read live from the official source.
"""
from pathlib import Path
import json, re, unicodedata, html, datetime

CATALOG_FILE = Path(__file__).resolve().parents[1] / 'data/proxy_catalog.json'
BASE = ''            # site_url 的路径前缀（子目录预览时需要）
_SEARCH_DOCS = []    # 供 MiniSearch 使用的页面索引，on_page_content 收集、on_post_build 写出

GROUPS = [
    ('desktop', '桌面客户端', '▣'),
    ('android', 'Android 客户端', '◈'),
    ('apple', 'Apple 平台', '◇'),
    ('special', 'HarmonyOS 与 SteamOS', '◉'),
    ('router', '路由器与 OpenWrt', '⌘'),
    ('root', 'Android Root 模块', '⌁'),
    ('core', '代理核心', '▦'),
    ('tunnel', 'VPN 与隧道工具', '⇄'),
    ('browser', '浏览器代理扩展', '◎'),
    ('tools', '面板与订阅工具', '⊞'),
    ('rules', '规则集与脚本', '≡'),
]
CLIENT_CATEGORIES = {'desktop', 'android', 'apple', 'special', 'tunnel'}
DESKTOP = {'Windows', 'macOS', 'Linux'}
APPLE = {'iOS', 'iPadOS', 'macOS', 'tvOS'}
SPECIAL = {'HarmonyOS NEXT', 'SteamOS'}
HISTORICAL = {'已归档', '停止维护'}


def load_entries():
    data = json.loads(CATALOG_FILE.read_text(encoding='utf-8'))
    return data['entries']


def matches_group(entry, gid):
    category = entry['category']
    platforms = set(entry.get('platforms') or [])
    if gid == 'all':
        return True
    if category not in CLIENT_CATEGORIES:
        return category == gid
    if gid == 'android':
        return 'Android' in platforms
    if gid == 'desktop':
        return bool(platforms & DESKTOP)
    if gid == 'apple':
        return bool(platforms & APPLE)
    if gid == 'special':
        return bool(platforms & SPECIAL)
    return category == gid


def normalize(value):
    value = unicodedata.normalize('NFKC', value or '').lower()
    value = value.replace('安卓', ' android ').replace('鸿蒙', ' harmonyos ').replace('苹果', ' apple ')
    value = re.sub(r'[^\w\u4e00-\u9fff]+', ' ', value)
    return ' '.join(value.split())


def compact(value):
    return normalize(value).replace(' ', '')


def search_blob(entry):
    parts = [entry.get('name', ''), entry['id']] + list(entry.get('aliases') or [])
    parts += [entry.get('desc', ''), entry.get('family', ''), entry.get('status', ''), entry.get('maintainer', '')]
    parts += list(entry.get('platforms') or []) + list(entry.get('tags') or [])
    if set(entry.get('platforms') or []) & APPLE:
        parts.append('Apple')
    return normalize(' '.join(parts))


def release_list_url(url):
    m = re.match(r'^https?://github\.com/([^/]+)/([^/]+)/releases/(?:tag|download)/.*$', url or '', re.I)
    return f'https://github.com/{m.group(1)}/{m.group(2)}/releases' if m else (url or '')


def actions(entry):
    links = []
    if entry.get('download_url'):
        links.append(('下载 / 发布', release_list_url(entry['download_url'])))
    if entry.get('app_store_url') and entry['app_store_url'] != entry.get('download_url'):
        links.append(('App Store', entry['app_store_url']))
    if entry.get('homepage'):
        links.append(('官网 / 文档', entry['homepage']))
    if entry.get('repository'):
        links.append(('项目仓库', entry['repository']))
    if not links:
        links.append(('官方入口', entry['url']))
    seen, out = set(), []
    for name, url in links:
        key = url.rstrip('/')
        if key in seen:
            continue
        seen.add(key)
        out.append((name, url))
    return out


DETAIL_FIELDS = ('id', 'name', 'url', 'repository', 'source_url', 'platforms', 'icon_kind', 'icon_source', 'status',
                 'requirements_doc_url', 'requirements_source_url', 'related_links', 'download_url',
                 'release_url', 'app_store_url', 'aliases', 'homepage')


def esc(value):
    return html.escape(str(value if value is not None else ''), quote=True)


def render_card(entry):
    platforms = ''.join(f'<span class="entry-platform">{esc(p)}</span>' for p in entry.get('platforms') or [])
    icon = entry.get('icon') or ''
    if icon.startswith('/proxy-icons-v2/'):
        # 目录里存的是 VitePress 公共路径，MkDocs 的静态资源统一放在 /assets/ 下
        icon = BASE + '/assets' + icon
    if icon:
        kind = '项目头像' if entry.get('icon_kind') == 'project' else '图标'
        icon_html = (f'<img class="software-icon" src="{esc(icon)}" alt="{esc(entry["name"])} {kind}" '
                     f'width="48" height="48" loading="lazy" decoding="async">')
    else:
        icon_html = f'<span class="icon-fallback" aria-hidden="true">{esc(entry["name"][:2])}</span>'
    links = ''.join(
        f'<a href="{esc(url)}"{" class=\"primary\"" if i == 0 and entry.get("download_url") else ""} '
        f'target="_blank" rel="noopener noreferrer">{esc(name)}<span aria-hidden="true">↗</span></a>'
        for i, (name, url) in enumerate(actions(entry)))
    status_class = ' is-historical' if entry.get('status') in HISTORICAL else ''
    maintainer = f'<span>{esc(entry["maintainer"])}</span>' if entry.get('maintainer') else ''
    return f'''<li class="catalog-entry" data-id="{esc(entry['id'])}"
    data-platforms="{esc('|'.join(entry.get('platforms') or []))}"
    data-family="{esc(entry.get('family'))}"
    data-status="{esc(entry.get('status'))}"
    data-date="{esc(entry.get('release_date'))}"
    data-group="{esc(entry['category'])}"
    data-compact="{esc(compact(' '.join([entry["name"], entry["id"]] + list(entry.get("aliases") or []))))}"
    data-search="{esc(search_blob(entry))}">
  <div class="entry-header">
    <div class="icon-wrap">{icon_html}</div>
    <div class="entry-heading">
      <a class="entry-name" href="{esc(entry['url'])}" target="_blank" rel="noopener noreferrer">{esc(entry['name'])}<span aria-hidden="true">↗</span></a>
      <div class="entry-subtitle"><span>{esc(entry.get('family'))}</span><span class="entry-version" hidden></span><span class="version-pending">版本尚未读取</span></div>
    </div>
    <span class="entry-status{status_class}">{esc(entry.get('status'))}</span>
  </div>
  <p class="entry-description">{esc(entry.get('desc'))}</p>
  <div class="entry-platforms">{platforms}</div>
  <div class="entry-facts"><span class="fact-date" hidden>发布于 <time></time></span><span class="fact-license" hidden></span>{maintainer}<span class="fact-hint">展开详情读取官方数据</span></div>
  <div class="entry-actions">{links}</div>
  <details class="entry-details">
    <summary>详细信息与安装包<span aria-hidden="true">＋</span></summary>
    <div class="details-mount" data-loaded="0"></div>
  </details>
</li>'''


def render_section(gid, title, symbol, entries):
    cards = '\n'.join(render_card(e) for e in entries)
    return f'''<section id="{gid}" class="catalog-group">
  <header class="catalog-group-heading"><h2>{esc(title)}</h2><span class="group-count">{len(entries)} 项</span></header>
  <ul class="catalog-list">
{cards}
  </ul>
</section>'''


def controls(entries, show_groups):
    platforms = sorted({p for e in entries for p in (e.get('platforms') or [])})
    families = sorted({e.get('family') for e in entries if e.get('family')})
    group_options = ''.join(
        f'<option value="{gid}">{esc(title)} · {sum(1 for e in entries if e["category"] == gid)}</option>'
        for gid, title, _ in GROUPS) if show_groups else ''
    group_select = (f'<label class="catalog-select"><span>软件分类</span>'
                    f'<select data-filter="group" aria-label="按分类筛选"><option value="all">全部分类</option>{group_options}</select></label>'
                    if show_groups else '')
    return f'''<div class="catalog-controls" role="search" aria-label="筛选代理软件">
  <div class="control-primary">
    <label class="catalog-search"><span>查找软件</span><input data-filter="query" type="search" placeholder="例如 Clash Mi、clashmi、小火箭、安卓" autocomplete="off"></label>
    <label class="catalog-select"><span>设备平台</span><select data-filter="platform" aria-label="按平台筛选"><option value="all">全部平台</option>{''.join(f'<option value="{esc(p)}">{esc(p)}</option>' for p in platforms)}</select></label>
  </div>
  <div class="control-secondary">
    {group_select}
    <label class="catalog-select"><span>核心 / 生态</span><select data-filter="family" aria-label="按核心筛选"><option value="all">全部核心</option>{''.join(f'<option value="{esc(f)}">{esc(f)}</option>' for f in families)}</select></label>
    <label class="catalog-select"><span>排序</span><select data-filter="sort" aria-label="排序方式"><option value="default">默认顺序</option><option value="name">名称 A–Z</option><option value="updated">最近发布</option></select></label>
  </div>
  <div class="control-footer"><p class="catalog-count" aria-live="polite"><strong data-role="visible">{len(entries)}</strong> / {len(entries)} 个独立项目</p><label class="history-toggle"><input data-filter="historical" type="checkbox">隐藏归档 / 停更</label><button class="catalog-clear" type="button" data-role="clear">重置筛选</button></div>
  <p class="scope-note" data-role="scope" hidden></p>
</div>
<nav class="category-shortcuts" aria-label="代理工具分类">{''.join(f'<a href="#{gid}">{esc(title)}</a>' for gid, title, _ in GROUPS if any(matches_group(e, gid) for e in entries))}</nav>''' if show_groups else f'''<div class="catalog-controls" role="search" aria-label="筛选代理软件">
  <div class="control-primary">
    <label class="catalog-search"><span>查找软件</span><input data-filter="query" type="search" placeholder="例如 Clash Mi、clashmi、小火箭、安卓" autocomplete="off"></label>
    <label class="catalog-select"><span>设备平台</span><select data-filter="platform" aria-label="按平台筛选"><option value="all">全部平台</option>{''.join(f'<option value="{esc(p)}">{esc(p)}</option>' for p in platforms)}</select></label>
  </div>
  <div class="control-secondary">
    <label class="catalog-select"><span>核心 / 生态</span><select data-filter="family" aria-label="按核心筛选"><option value="all">全部核心</option>{''.join(f'<option value="{esc(f)}">{esc(f)}</option>' for f in families)}</select></label>
    <label class="catalog-select"><span>排序</span><select data-filter="sort" aria-label="排序方式"><option value="default">默认顺序</option><option value="name">名称 A–Z</option><option value="updated">最近发布</option></select></label>
  </div>
  <div class="control-footer"><p class="catalog-count" aria-live="polite"><strong data-role="visible">{len(entries)}</strong> / {len(entries)} 个独立项目</p><label class="history-toggle"><input data-filter="historical" type="checkbox">隐藏归档 / 停更</label><button class="catalog-clear" type="button" data-role="clear">重置筛选</button></div>
</div>'''


NOTE = ('<p class="catalog-note">每个项目只计数一次。跨平台软件可在多个平台分类中检索，因此平台分类的数量不能相加。'
        '版本、发布日期与安装包全部实时读取自官方来源，未读取成功时不显示任何预存数据；公开仓库不等于仍在维护。'
        '软件图标优先使用官方资产，项目头像在详情中注明来源。</p>')

EMPTY = ('<div class="catalog-empty" hidden><h2>没有符合当前筛选的项目</h2>'
         '<p>试试减少关键词、切换为全部分类，或重置筛选。</p>'
         '<button type="button" data-role="clear-empty">显示所有项目</button></div>')


def render_catalog(group):
    entries = load_entries()
    show_groups = group in ('', 'all')
    if show_groups:
        # 总览页按 category 分组：每个项目只出现一次（跨平台客户端不重复计入）。
        sections = [render_section(gid, title, symbol, [e for e in entries if e['category'] == gid])
                    for gid, title, symbol in GROUPS]
        selected = [e for e in entries]
    else:
        title = next((t for gid, t, _ in GROUPS if gid == group), group)
        symbol = next((s for gid, _, s in GROUPS if gid == group), '▣')
        selected = [e for e in entries if matches_group(e, group)]
        sections = [render_section(group, title, symbol, selected)]
    payload = [{k: e.get(k) for k in DETAIL_FIELDS} for e in selected]
    data = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return f'''<div class="proxy-catalog" data-group="{esc(group or 'all')}">
{controls(entries, show_groups)}
{''.join(sections)}
{EMPTY}
{NOTE}
<script type="application/json" data-role="catalog-data">{data}</script>
</div>'''


def on_page_markdown(markdown, page, config, files):
    def repl(match):
        return render_catalog(match.group(1))
    return re.sub(r'<!--\s*catalog:([a-z]*)\s*-->', repl, markdown)


def _plain_text(html_text):
    # 标题的 ¶ 锚点不该进搜索摘要
    text = re.sub(r'(?is)<a[^>]*class="headerlink"[^>]*>.*?</a>', ' ', html_text)
    text = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', text)
    text = re.sub(r'(?s)<[^>]+>', ' ', text)
    text = html.unescape(text)
    return re.sub(r'\s+', ' ', text).strip()


def on_page_content(html_text, page, config, files):
    if page.url.startswith(('assets/', 'javascripts/')):
        return html_text
    title = page.meta.get('title') or page.title or page.url
    _SEARCH_DOCS.append({'location': page.url, 'title': title, 'text': _plain_text(html_text)[:20000]})
    return html_text


def _version_assets(site_dir):
    """给 CSS/JS 加内容哈希文件名并重写引用：CDN 按文件名缓存，同名文件会长期发旧版本。"""
    import hashlib
    site = Path(site_dir)
    targets = list((site / 'assets' / 'stylesheets').glob('extra*.css')) + list((site / 'javascripts').glob('*.js'))
    mapping = {}
    for path in targets:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
        if re.search(r'\.[0-9a-f]{8}\.(css|js)$', path.name):
            continue
        new_name = f'{path.stem}.{digest}{path.suffix}'
        new_path = path.with_name(new_name)
        if not new_path.exists():
            new_path.write_bytes(path.read_bytes())
        mapping[path.name] = new_name
    if not mapping:
        return
    for file in list(site.rglob('*.html')) + list((site / 'javascripts').glob('*.js')) + list((site / 'assets' / 'stylesheets').glob('*.css')):
        text = file.read_text(encoding='utf-8', errors='ignore')
        updated = text
        for old, new in mapping.items():
            updated = updated.replace(old, new)
        if updated != text:
            file.write_text(updated, encoding='utf-8')


def on_post_build(config):
    out = Path(config['site_dir']) / 'search' / 'bmk-index.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(_SEARCH_DOCS, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    _version_assets(config['site_dir'])


def on_config(config):
    global BASE
    from urllib.parse import urlparse
    BASE = urlparse(config.get('site_url') or '').path.rstrip('/')
    _SEARCH_DOCS.clear()
    entries = load_entries()
    config.extra['year'] = datetime.date.today().year
    config.extra['proxy_total'] = len(entries)
    config.extra['proxy_count'] = {gid: sum(1 for e in entries if matches_group(e, gid)) for gid, _, _ in GROUPS}
    return config

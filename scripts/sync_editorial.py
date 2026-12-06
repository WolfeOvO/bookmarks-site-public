#!/usr/bin/env python3
"""Sync home/about/source counters. Dry-run by default; no network or build.

Only index.md, about.md and xiaoshuai/index.md are writable. Initial home/about
migration requires the known legacy body fingerprint; afterwards only delimited
owned blocks are replaced. Keep manual additions outside those markers. Imported
counts are sums of per-page declared counts, NOT cross-page unique URL counts.
A partial staging tree may use --source-docs-dir as a read-only fallback; existing
staged files always win. The proxy catalog has exactly one authoritative path.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

MASTER = Path(__file__).resolve().parents[1] / 'data/proxy_catalog.json'
LEGACY = {
    'index.md': '752385fd50b373a906683209ba4518ec8025eaf456876a81e2874f102961d7c7',
    'about.md': 'eba8a7fc2507c8f92b59b9f8f7825f3ef06fb2a043a6aea04c540c6faf355c57',
}


def body_parts(text):
    match = re.match(r'\A---\n.*?\n---\n', text, re.S)
    if not match:
        raise ValueError('expected YAML front matter')
    return text[:match.end()], text[match.end():]


class Sources:
    def __init__(self, docs, fallback=None):
        self.docs, self.fallback = docs, fallback
        self.provenance = {}

    def read(self, relative):
        path = self.docs / relative
        if not path.exists() and self.fallback:
            path = self.fallback / relative
        self.provenance[str(relative)] = str(path)
        return path.read_text(encoding='utf-8')

    def paths(self, pattern):
        found = set()
        for root in (self.docs, self.fallback):
            if root:
                found.update(str(p.relative_to(root)) for p in root.glob(pattern))
        return sorted(found)


def source_line(text):
    """Read a generated source line in legacy or semantic-wrapper form."""
    body = body_parts(text)[1]
    match = re.search(r'<div class="bmk-source" markdown="1">\s*\n(.*?)\n</div>', body, re.S)
    if not match:
        match = re.search(r'^\*[^\n]+\*$', body, re.M)
    if not match:
        raise ValueError('missing generated page source/count line')
    return match.group()


def heading_count(text, pattern):
    """Read the source line immediately below H1, never stale description YAML."""
    value = re.search(pattern, source_line(text))
    if not value:
        raise ValueError(f'missing source count matching {pattern!r}')
    return int(value.group(1).replace(',', ''))


def collect_counts(sources):
    def count(path, pattern):
        try:
            return heading_count(sources.read(path), pattern)
        except ValueError as error:
            raise ValueError(f'{path}: {error}') from error

    catalog = json.loads(MASTER.read_text(encoding='utf-8'))
    entries = catalog['entries']
    if not entries or len({e['id'] for e in entries}) != len(entries):
        raise ValueError('empty catalog or duplicate proxy identifiers')
    data = {'proxies': len(entries), 'authors': {}}
    for path in sources.paths('imported/xs-*.md'):
        text = sources.read(path)
        headings = re.findall(r'^(#{2,6})\s+.+$', text, re.M)
        depth = min(map(len, headings)) if headings else None
        data['authors'][Path(path).stem] = {
            'count': count(path, r'去重后 ([\d,]+) 条'),
            'sections': sum(len(h) == depth for h in headings),
        }
    if not data['authors']:
        raise ValueError('no imported author pages')
    data['xs'] = sum(a['count'] for a in data['authors'].values())
    data['rc'] = 0
    for path in sources.paths('imported/rc-*.md'):
        if Path(path).name == 'rc-college.md':  # explicitly an entry-free placeholder
            continue
        data['rc'] += heading_count(sources.read(path), r'([\d,]+) 条')
    more_paths = [p for p in sources.paths('more/*.md') if Path(p).name != 'index.md']
    data['more'] = sum(heading_count(sources.read(p), r'([\d,]+) 条') for p in more_paths)
    data['more_sources'] = len(more_paths)
    for key, path, pattern in (

        ('games_other', 'games/others.md', r'([\d,]+) 条'),
        ('maps', 'maps/index.md', r'([\d,]+) 站'),
        ('map_groups', 'maps/index.md', r'([\d,]+) 组分类'),
        ('storage', 'storage.md', r'([\d,]+) 站'),
        ('proxy_nav', 'proxies-nav/index.md', r'([\d,]+) 站'),
        ('proxy_groups', 'proxies-nav/index.md', r'([\d,]+) 组分类'),
        ('shelf', 'shelf.md', r'([\d,]+) 部馆藏'),
        ('translations', 'shelf.md', r'([\d,]+) 个译本'),
    ):
        data[key] = heading_count(sources.read(path), pattern)
    data['encyclopedia'] = {}
    for slug in ('wikimedia', 'general', 'gaming', 'scp', 'humor', 'media', 'wiki-index',
                 'academic', 'tech', 'world', 'vertical', 'community'):
        text = sources.read(f'{slug}.md')
        translations = re.search(r'([\d,]+) 个译本', source_line(text))
        data['encyclopedia'][slug] = {
            'count': heading_count(text, r'共 ([\d,]+) 部'),
            'translations': int(translations.group(1).replace(',', '')) if translations else None,
        }
    topics = sources.read('imported/rc-search-topics.md')
    data['rc_topics'] = len(set(re.findall(r'https://www\.runningcheese\.cn/s\d+', source_line(topics))))
    data['rc_offline_categories'] = len(sources.paths('imported/rc-bm-*.md'))
    roots = [p for p in sources.paths('archive/*/index.md')
             if re.search(r'^source_url:', sources.read(p), re.M)]
    root_set = set(roots)
    data['archive_sites'] = len(roots)
    data['archive'] = sum(p not in root_set and bool(re.search(r'^source_url:', sources.read(p), re.M))
                          for p in sources.paths('archive/**/*.md'))
    policy = json.loads((Path(__file__).resolve().parents[1]/'data/external-sites.json').read_text())
    data['recommended_sites'] = len(policy['sites'])
    return data


def owned(text, name, content):
    start, end = f'<!-- sync-editorial:{name}:start -->', f'<!-- sync-editorial:{name}:end -->'
    block = start + '\n\n' + content.strip() + '\n\n' + end
    if start in text or end in text:
        if text.count(start) != 1 or text.count(end) != 1 or text.index(start) >= text.index(end):
            raise ValueError(f'malformed owned markers in {name}')
        return text[:text.index(start)] + block + text[text.index(end) + len(end):]
    front, body = body_parts(text)
    if hashlib.sha256(body.strip().encode()).hexdigest() != LEGACY[name]:
        raise ValueError(f'{name}: unknown unmarked body; manual edits preserved, migration needs review')
    return front + '\n' + block + '\n'


def home_content(text, data):
    """Retain all existing cards and URLs; only update known facts/grouping."""
    start = '<!-- sync-editorial:index.md:start -->'
    end = '<!-- sync-editorial:index.md:end -->'
    if start in text and end in text:
        text = text.split(start, 1)[1].split(end, 1)[0]
    cards = re.findall(r'^-   .*?(?=^-   |^</div>)', text, re.M | re.S)
    if not cards:
        raise ValueError('home has no native grid cards')
    groups = [[], [], []]
    imported = ('__小帅书签__', '__奶酪书签__', '__更多书签__')
    encyclopedia = ('__维基媒体家族__', '__综合与社区百科__', '__游戏百科__', '__异常与创作__',
                    '__幽默与怪奇__', '__影视与文学__', '__wiki 索引与农场__', '__学术与科学__',
                    '__计算机与技术__', '__世界大百科__', '__垂直与专题百科__', '__社区大条目__')
    for card in cards:
        first = card.splitlines()[0]
        if '__出海工具推荐__' in first or '__行书指南__' in first:
            continue
        for label, value, pattern in (

            ('__地图导航__', data['maps'], r'\d+(?= 站)'),
            ('__网盘__', data['storage'], r'\d+(?= 站)'),
            ('__小帅书签__', data['xs'], r'\d+(?= 条)'),
            ('__奶酪书签__', data['rc'], r'\d+(?= 条)'),
            ('__更多书签__', data['more'], r'\d+(?= 条)'),
            ('__代理工具__', data['proxies'], r'\d+(?= 项)'),
            ('__代理导航__', data['proxy_nav'], r'\d+(?= 站)'),
        ):
            if label in first:
                card = re.sub(pattern, str(value), card, count=1)
        for slug, counts in data['encyclopedia'].items():
            if f']({slug}/)' in card:
                card = re.sub(r'\d+(?= 部)', str(counts['count']), card, count=1)
                if counts['translations'] is not None:
                    if re.search(r'\d+ 译本', card):
                        card = re.sub(r'\d+ 译本', f"{counts['translations']} 译本", card, count=1)
                    else:
                        card = re.sub(r'(\d+ 部)', rf"\1 · {counts['translations']} 译本", card, count=1)
                else:
                    card = re.sub(r' · \d+ 译本', '', card)
        if '__奶酪书签__' in first:
            card = re.sub(r'\d+ 个专题详情页', f"{data['rc_topics']} 个专题详情页", card)
            card = re.sub(r'\d+ 分类', f"{data['rc_offline_categories']} 分类", card)
        if '__小帅书签__' in first:
            card = re.sub(r'\d+ 位作者', f"{len(data['authors'])} 位作者", card)
        if '__MC导航__' in first or '__MC 导航__' in first:
            card = '-   ⛏️ __MC 仓库__\n\n    ---\n\n    Minecraft 版本、资源、工具与社区的独立仓库\n\n    [:octicons-arrow-right-24: 访问](https://mc.example.com/)'
        if '__地图导航__' in first:
            card = re.sub(r'\d+ 组分类', f"{data['map_groups']} 组分类", card)
        if '__代理导航__' in first:
            card = re.sub(r'\d+ 组分类', f"{data['proxy_groups']} 组分类", card)
        if '__更多书签__' in first:
            card = re.sub(r'\d+ 份来源', f"{data['more_sources']} 份来源", card)
        if '__游戏版本库__' in first:
            card = card.replace('本站自建 · Minecraft Java / 基岩全平台与星露谷，按版本号聚合多源下载',
                                '本站自建的游戏版本索引，按平台与版本号查找下载入口')
        card = card.replace('https://gamelib.example.com/', 'https://game.example.com/').replace('https://games.example.com/', 'https://game.example.com/')
        groups[1 if any(x in first for x in imported) else 2 if any(x in first for x in encyclopedia) else 0].append(card.strip())
    if not any('__资料推荐__' in c for c in groups[0]):
        groups[0].append('-   📖 __资料推荐__\n\n    ---\n\n    博客与资料站精选 · 一句话介绍，直接阅读原站\n\n    [:octicons-arrow-right-24: 浏览推荐](archive/)')
    intro = ('# 储物间 · Storage\n\n'
             '个人自托管的网络资源索引，按主题整理游戏、代理工具、地图、网盘与百科入口，'
             '并提供外部书签与资料站推荐。来源、更新方式和核查范围请见 [关于](about.md)。\n\n'
             '从下面的主题进入；外部导入链接未逐条复核可达性。')
    sections = [intro]
    for title, cards in zip(('按主题找资源', '按来源读书签', '浏览百科书架'), groups):
        sections.append(f'## {title}\n\n<div class="grid cards" markdown>\n\n' + '\n\n'.join(cards) + '\n\n</div>')
    return '\n\n'.join(sections)


def about_content(d):
    return f'''# 关于 · 储物间

「储物间」是个人自托管的网络资源索引，与所收录站点无隶属关系。主题导航、外部书签与资料推荐采用不同维护方式，不将导入等同于逐条核验。

## 内容与范围

- **游戏导航**：{d['games_other']} 条游戏与工具；Minecraft 内容已独立整理，不在储物间重复收录。
- **代理工具**：{d['proxies']} 项客户端、路由插件、核心、规则集与订阅工具；**代理导航**为独立的信息资源站目录，{d['proxy_nav']} 站、{d['proxy_groups']} 组分类。
- **地图导航与网盘**：地图 {d['maps']} 站、{d['map_groups']} 组分类，网盘与云存储 {d['storage']} 站。
- **百科书架**：{d['shelf']} 部馆藏、{d['translations']} 个译本，按主题与语言入口查阅。
- **外部书签**：小帅 {len(d['authors'])} 位作者、{d['xs']} 条；奶酪 {d['rc']} 条；更多书签 {d['more_sources']} 份来源、{d['more']} 条。
- **资料推荐**：{d['recommended_sites']} 个站点，仅保留简短介绍与原站入口，不转载正文。
- **游戏版本库**：本站另行维护的版本索引，源码以 MIT 协议开源在 [GitHub](https://github.com/WolfeOvO/mc-version-library)。

!!! info "计数口径"
    代理项目数来自唯一主目录；书签条数汇总当前导入页页头的计数，不表示跨作者、跨页面全局去重。其他板块沿用对应来源页的统计口径。统计是收录规模，不是可达性或安全性保证。

## 来源类型与更新方式

本站整理的主题导航
:   按主题分类，优先保留官方站点、文档与长期维护的资料库。混合人工目录的上游变化需核对后合并，不整页自动覆盖人工补充。

公开网页书签
:   小帅公开书签与可读取的奶酪页面由同步流程持续跟随上游；网络、认证或页面结构异常时保留旧内容并报告阻塞。具体来源与抓取日期以各页声明为准，不把同步运行等同于全部来源已更新。

离线快照
:   奶酪完整书签压缩包与「更多书签」的 HTML、PDF、分享包来自本地导入。没有可核验公开更新源时保持离线快照，不以相似网页冒充原始文件的持续更新。

资料推荐
:   博客与资料站直接链接到原站，不定时抓取全文，不导入原站 CSS 或交互脚本。旧文章地址跳转至已记录的原文；没有对应原文的自动目录跳转至已知的上级入口。

代理项目实时字段
:   GitHub 项目的版本、发布与安装包等字段在浏览页面时请求官方 GitHub 数据（经本站接口转发，可能缓存）；读取失败或额度受限时按页面提示前往官方。App Store、Telegram 等非 GitHub 来源不适用此接口，不承诺全部项目字段实时刷新。

!!! warning "使用前核实"
    外部书签**未逐条复核可达性**；普通外链不等于持续镜像源。旧链接、免费节点与第三方下载可能失效或存在风险，登录、付款或安装前应核对官方出处、许可与校验信息。收录不代表推荐，内容版权归各原作者。

## 如何查找与核对

1. 从首页主题或左侧分类导航进入；小帅书签先选作者，百科按主题和语言版本查找。
2. 代理工具使用分类导航、平台标签页和项目详情页；GitHub 字段以页面读取状态为准，需要时访问官方发布页。
3. 遇到旧内容，先看该页来源声明与日期，再对照原文；离线快照与源站现状可能不同。

!!! tip "导航与搜索"
    分类页的目录可用于页内定位；⭐ 与标签表示编辑标记或内容属性，不构成质量保证。仅在当前版本显示搜索入口时使用站内搜索；不同构建的搜索能力可能不同，不保证所有版本均支持全文检索。
'''


def update_author_index(text, data):
    total, authors = data['xs'], len(data['authors'])
    text = re.sub(r'\d+ 位作者', f'{authors} 位作者', text)
    text = re.sub(r'([·、])\s*[\d,]+ 条去重链接', lambda m: f'{m[1]} {total:,} 条收录链接（各页内去重）', text)
    # Subsequent passes accept the clarified count wording as well.
    text = re.sub(r'[\d,]+ 条收录链接（各页内去重）', f'{total:,} 条收录链接（各页内去重）', text)
    text = re.sub(r' · 抓取于 \d{4}-\d{2}-\d{2}', ' · 各页抓取日期见来源声明', text)
    text = re.sub(r'小帅站点上共有 \d+ 份公开书签', f'这里按 {authors} 位作者汇集公开书签', text)
    pattern = r'(^-   \*\*\[[^\n]+\]\(\.\./imported/(xs-[^/]+)/\)\*\*.*?)(?=^-   |^</div>)'
    def card(match):
        key = match.group(2)
        if key not in data['authors']:
            raise ValueError(f'author index target not found: {key}')
        a = data['authors'][key]
        return re.sub(r'[\d,]+ 条 · [^\n]+', f"{a['count']:,} 条 · {a['sections']} 个顶层小节", match.group())
    text = re.sub(pattern, card, text, flags=re.M | re.S)
    text = re.sub(r'^- \*\*搜索\*\*：.*$', '- **查找**：先选作者，再用页内目录定位；仅在当前版本显示搜索入口时使用站内搜索。', text, flags=re.M)
    return text


def synchronize(docs, fallback=None, apply=False):
    docs = docs.resolve()
    sources = Sources(docs, fallback.resolve() if fallback else None)
    data = collect_counts(sources)
    pending = {}
    for name in ('index.md', 'about.md', 'xiaoshuai/index.md'):
        path = docs / name
        if path.is_symlink() or not path.resolve().is_relative_to(docs):
            raise ValueError(f'refusing external/symlink write target: {path}')
        text = path.read_text(encoding='utf-8')
        if name == 'index.md':
            updated = owned(text, name, home_content(text, data))
        elif name == 'about.md':
            updated = owned(text, name, about_content(data))
        else:
            updated = update_author_index(text, data)
        if updated != text:
            pending[name] = updated
    # All parsing and migration validation complete before the first write.
    if apply:
        for name, content in pending.items():
            (docs / name).write_text(content, encoding='utf-8')
    return {'mode': 'apply' if apply else 'dry-run', 'status': 'changed' if pending else 'unchanged',
            'changed': list(pending), 'counts': data, 'catalog': str(MASTER),
            'source_files': sources.provenance}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--docs-dir', type=Path, required=True)
    parser.add_argument('--source-docs-dir', type=Path, help='Read-only fallback for a partial staging tree')
    parser.add_argument('--apply', action='store_true', help='Write changes only beneath --docs-dir')
    args = parser.parse_args()
    try:
        print(json.dumps(synchronize(args.docs_dir, args.source_docs_dir, args.apply), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as error:
        print(f'EDITORIAL_FAILED: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

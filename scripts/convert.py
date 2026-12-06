#!/usr/bin/env python3
"""Convert the VitePress collection site into a MkDocs source tree.

Only mechanical, verifiable transforms:
  * keep front matter keys MkDocs/Material understand (title, description), drop VitePress-only keys
  * VitePress `::: info Title` containers -> Material `!!! info "Title"` with indented body
  * `<ProxyCatalog initial-group="x" />` + `<script setup>` -> `<!-- catalog:x -->` placeholder
  * absolute internal links get their canonical trailing slash (use_directory_urls)
Nothing else in the body is touched, so bullet text, wtags spans and external links stay byte-identical.
"""
from pathlib import Path
import re, shutil, json, sys

SRC = Path('/srv/wiki/docs')
DST = Path('/srv/bookmarks/mkdocs/docs')
PUBLIC = Path('/srv/wiki/docs/public')

KEEP_KEYS = {'title', 'description'}
PROXY_GROUPS = {'desktop', 'android', 'apple', 'router', 'root', 'special', 'core', 'tunnel', 'browser', 'tools', 'rules'}


def split_front(text: str):
    if not text.startswith('---\n'):
        return None, text
    end = text.find('\n---\n', 4)
    if end == -1:
        return None, text
    return text[4:end], text[end + 5:]


def parse_simple_yaml(block: str):
    """Front matter here is flat key: value / lists of maps — parse just the keys we keep."""
    out = {}
    for line in block.splitlines():
        m = re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$', line)
        if not m:
            continue
        key, raw = m.group(1), m.group(2).strip()
        if raw.startswith('"') and raw.endswith('"'):
            raw = raw[1:-1]
        elif raw.startswith("'") and raw.endswith("'"):
            raw = raw[1:-1]
        if raw and not raw.startswith(('|', '>')):
            out[key] = raw
    return out


def routes_map(files):
    routes = {}
    for f in files:
        rel = f.relative_to(SRC).as_posix()
        stem = rel[:-3]
        if stem.endswith('/index'):
            routes['/' + stem[:-6] if len(stem) > 6 else '/'] = ('/' + stem[:-6] + '/') if len(stem) > 6 else '/'
        elif stem == 'index':
            routes['/'] = '/'
        else:
            routes['/' + stem] = '/' + stem + '/'
    return routes


def fix_links(text: str, routes):
    def repl_md(m):
        target = m.group(1)
        path = target.split('#', 1)[0].rstrip('/')
        anchor = '#' + target.split('#', 1)[1] if '#' in target else ''
        new = routes.get(path)
        return f']({new}{anchor})' if new else m.group(0)

    text = re.sub(r'\]\((/[^)\s]*)\)', repl_md, text)

    def repl_href(m):
        target = m.group(2)
        path = target.split('#', 1)[0].rstrip('/')
        anchor = '#' + target.split('#', 1)[1] if '#' in target else ''
        new = routes.get(path)
        return f'{m.group(1)}="{new}{anchor}"' if new else m.group(0)

    return re.sub(r'(href)="(/[^"]*)"', repl_href, text)


def convert_container(text: str):
    out, lines, i = [], text.split('\n'), 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r'^:::\s*(\w+)\s*(.*)$', line)
        if m and m.group(1) != ':' :
            kind, title = m.group(1), m.group(2).strip()
            body, i = [], i + 1
            while i < len(lines) and lines[i].strip() != ':::':
                body.append(lines[i])
                i += 1
            i += 1
            head = f'!!! {kind}' + (f' "{title}"' if title else '')
            out.append(head)
            for b in body:
                out.append(('    ' + b) if b.strip() else '')
            continue
        out.append(line)
        i += 1
    return '\n'.join(out)


def main():
    files = sorted(p for p in SRC.rglob('*.md') if '.vitepress' not in p.parts and 'node_modules' not in p.parts)
    routes = routes_map(files)
    DST.mkdir(parents=True, exist_ok=True)
    report = []
    for f in files:
        rel = f.relative_to(SRC)
        raw = f.read_text(encoding='utf-8')
        fm_text, body = split_front(raw)
        fm = parse_simple_yaml(fm_text) if fm_text else {}

        # Vue component pages -> hook placeholders
        group = ''
        gm = re.search(r'<ProxyCatalog[^>]*initial-group="([^"]+)"', body)
        if gm:
            group = gm.group(1)
        elif '<ProxyCatalog' in body:
            group = 'all'
        body = re.sub(r'<script setup>.*?</script>\s*', '', body, flags=re.S)
        body = re.sub(r'<ProxyCatalog[^>]*/>\s*', f'<!-- catalog:{group} -->\n' if group else '', body)

        body = convert_container(body)
        body = fix_links(body, routes)

        out_fm = []
        title = fm.get('title')
        desc = fm.get('description')
        if title:
            out_fm.append(f'title: {title}')
        if desc:
            out_fm.append(f'description: {desc}')
        if rel.as_posix() == 'index.md':
            # 首页由手写 Markdown（Material grid cards）维护，转换时不要覆盖
            report.append({'page': rel.as_posix(), 'group': '', 'bytes': 0, 'skipped': True})
            continue
        if title is None and rel.as_posix() != 'index.md':
            h1 = re.search(r'^#\s+(.+)$', body, re.M)
            if h1:
                out_fm.insert(0, f'title: {h1.group(1).strip()}')

        target = DST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        text = ('---\n' + '\n'.join(out_fm) + '\n---\n\n' + body.lstrip('\n')) if out_fm else body
        target.write_text(text, encoding='utf-8')
        report.append({'page': rel.as_posix(), 'group': group, 'bytes': len(text)})

    # assets
    assets = DST / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    for name in ['favicon.svg', 'logo.svg', 'robots.txt']:
        if (PUBLIC / name).exists():
            shutil.copy2(PUBLIC / name, assets / name)
    icons_src = PUBLIC / 'proxy-icons-v2'
    icons_dst = assets / 'proxy-icons-v2'
    if icons_src.is_dir():
        if icons_dst.exists():
            shutil.rmtree(icons_dst)
        shutil.copytree(icons_src, icons_dst)

    (Path('/srv/bookmarks/mkdocs') / 'conversion-report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('PAGES', len(report), 'ICONS', len(list(icons_dst.glob('*'))) if icons_src.is_dir() else 0,
          'GROUPS', sorted(r['group'] for r in report if r['group']))


if __name__ == '__main__':
    main()

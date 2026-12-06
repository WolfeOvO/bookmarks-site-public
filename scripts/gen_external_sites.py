#!/usr/bin/env python3
"""Render short, network-free site recommendations and historical redirect maps."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def valid_url(value):
    parsed = urlsplit(value)
    if parsed.scheme not in ('https', 'http') or not parsed.netloc or parsed.username or any(ord(c) < 32 for c in value):
        raise ValueError('Invalid external destination: ' + value)
    return value


def load_policy(path):
    policy = json.loads(Path(path).read_text('utf-8'))
    if policy.get('mode') != 'link_only' or not policy.get('sites'):
        raise ValueError('Expected an explicit link-only source policy')
    for name, row in policy['sites'].items():
        if not re.fullmatch(r'[a-z0-9-]+', name) or row['mode'] != 'link_only':
            raise ValueError('Only link-only sources may be recommended')
        valid_url(row['url'])
        if not row['name'].strip() or not row['description'].strip():
            raise ValueError('Missing site name or description')
    return policy


def render_index(policy):
    rows = ['---', 'title: 资料推荐', 'description: 博客与资料站精选，直接阅读原站。',
            'tags:', '  - 储物间', '  - 导航', '---', '', '# 资料推荐', '',
            '值得浏览的博客与资料站。点击名称前往原站，阅读完整内容并使用原站工具。', '']
    for row in policy['sites'].values():
        rows.append(f'- **[{row["name"]}]({row["url"]}){{: target="_blank" rel="noopener"}}** — {row["description"]}')
    rows += ['', '这里只保留简介与入口，不转载正文；内容、样式与更新以原站为准。', '']
    return '\n'.join(rows)


def collect_redirects(archive, policy):
    archive = Path(archive)
    pages = sorted(p for p in archive.rglob('*.md') if p != archive/'index.md')
    sources = {}
    for page in pages:
        rel = page.relative_to(archive)
        if rel.parts[0] not in policy['sites'] or page.is_symlink():
            raise ValueError('Out-of-scope historical page: ' + str(rel))
        found = re.search(r'^source_url:\s*(https?://\S+)\s*$', page.read_text('utf-8'), re.M)
        if found:
            sources[page] = valid_url(found[1])
    manifest = {}
    for page in pages:
        rel = page.relative_to(archive)
        route = '/archive/' + (rel.parent.as_posix()+'/' if page.name == 'index.md' else rel.with_suffix('').as_posix()+'/')
        if page in sources:
            url, kind = sources[page], 'original'
        else:
            # Generated local categories have no original page. Use the nearest
            # proven source ancestor, never invent an upstream path.
            url = policy['sites'][rel.parts[0]]['url']
            for parent in page.parent.parents:
                if parent == archive or archive not in parent.parents:
                    break
                if parent/'index.md' in sources:
                    url = sources[parent/'index.md']; break
            kind = 'generated_index_parent'
        manifest[route] = {'url': url, 'kind': kind, 'source_path': 'archive/'+rel.as_posix()}
    return manifest


def nginx_string(value):
    return json.dumps(value, ensure_ascii=False).replace('$', '\\$')


def render_nginx_map(manifest):
    lines = ['# Generated from historical source_url metadata; no crawler required.',
             'map_hash_max_size 32768;', 'map_hash_bucket_size 512;',
             'map $uri $nav_archive_destination {', '    default "";']
    seen = set()
    for route, row in sorted(manifest.items()):
        if not route.startswith('/archive/') or not route.endswith('/') or any(ord(c) < 32 for c in route):
            raise ValueError('Invalid historical route: '+route)
        url = valid_url(row['url'])
        for alias in (route, route.rstrip('/'), route+'index.html'):
            if alias.casefold() in seen:
                raise ValueError('Duplicate historical route: '+alias)
            seen.add(alias.casefold())
            lines.append('    '+nginx_string(alias)+' '+nginx_string(url)+';')
    return '\n'.join(lines + ['}', ''])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', type=Path, default=ROOT/'data/external-sites.json')
    parser.add_argument('--docs-dir', type=Path, default=ROOT/'docs')
    args = parser.parse_args()
    policy = load_policy(args.policy)
    target = args.docs_dir/'archive/index.md'
    text = render_index(policy)
    if not target.exists() or target.read_text('utf-8') != text:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, 'utf-8')
    print(json.dumps({'mode': 'link_only', 'sites': len(policy['sites']), 'output': str(target)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

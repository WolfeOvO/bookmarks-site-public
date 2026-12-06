#!/usr/bin/env python3
"""Expand proxy category nav mappings without reserializing unrelated YAML.

Run after gen_proxy_native.py (detail Markdown must already exist), before
preview-config generation. Defaults target this project's docs and mkdocs.yml.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'data/proxy_catalog.json'
CATEGORIES = ('desktop', 'android', 'apple', 'special', 'router', 'root', 'core',
              'tunnel', 'browser', 'tools', 'rules')


def generate(docs: Path, config: Path, catalog: Path) -> int:
    """Replace only the eleven category mappings; return entry count.

    Validation completes before the config is written. Category URLs stay .md
    source paths: these pages are not directory indexes.
    """
    docs, config, catalog = map(Path, (docs, config, catalog))
    entries = json.loads(catalog.read_text(encoding='utf-8'))['entries']
    grouped = {cat: [] for cat in CATEGORIES}
    ids = set()
    for cat in CATEGORIES:
        if not (docs / f'proxies/{cat}.md').is_file():
            raise ValueError(f'Missing category Markdown: proxies/{cat}.md')
    for entry in entries:
        category, ident, name = entry['category'], entry['id'], entry['name']
        if category not in grouped:
            raise ValueError(f'Unknown category: {category!r}')
        # Reject invalid source identifiers; never lowercase, slugify or repair.
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', ident):
            raise ValueError(f'Invalid source id: {ident!r}')
        if ident in ids:
            raise ValueError(f'Duplicate source id: {ident!r}')
        ids.add(ident)
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f'Missing name: {ident!r}')
        if not (docs / f'proxies/d/{ident}.md').is_file():
            raise ValueError(f'Missing detail Markdown: proxies/d/{ident}.md')
        grouped[category].append(entry)
    original = config.read_bytes().decode('utf-8')
    lines = original.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.rstrip() == '  - 代理工具:')
    end = next((i for i in range(start + 1, len(lines))
                if re.match(r'^  - \S', lines[i])), len(lines))
    replacements = []
    seen = set()
    i = start + 1
    while i < end:
        match = re.match(r'^( +)- (.+?):(?: (proxies/([^/]+)\.md))?\s*$', lines[i])
        if not match:
            i += 1
            continue
        pad, label, overview, cat = match.groups()
        stop = i + 1
        if overview is None:
            first = re.match(r'^' + pad + r'    - 分类总览: (proxies/([^/]+)\.md)\s*$',
                             lines[i + 1] if i + 1 < end else '')
            if not first:
                i += 1
                continue
            overview, cat = first.groups()
            while stop < end and (not lines[stop].strip() or
                                  len(lines[stop]) - len(lines[stop].lstrip()) > len(pad)):
                stop += 1
        if cat not in grouped:
            i += 1
            continue
        if cat in seen:
            raise ValueError(f'Duplicate category mapping: {cat}')
        seen.add(cat)
        newline = '\r\n' if lines[i].endswith('\r\n') else '\n'
        block = [f'{pad}- {label}:{newline}',
                 f'{pad}    - 分类总览: {overview}{newline}']
        for entry in grouped[cat]:
            name = json.dumps(entry['name'], ensure_ascii=False)
            block.append(f'{pad}    - {name}: proxies/d/{entry["id"]}.md{newline}')
        replacements.append((i, stop, ''.join(block)))
        i = stop
    if seen != set(CATEGORIES):
        raise ValueError(f'Missing category mappings: {sorted(set(CATEGORIES) - seen)}')
    for begin, stop, block in reversed(replacements):
        lines[begin:stop] = [block]
    result = ''.join(lines)
    if result != original:
        config.write_bytes(result.encode('utf-8'))
    return len(entries)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--docs', type=Path, default=ROOT / 'docs')
    parser.add_argument('--config', type=Path, default=ROOT / 'mkdocs.yml')
    parser.add_argument('--catalog', type=Path, default=CATALOG)
    args = parser.parse_args()
    count = generate(args.docs, args.config, args.catalog)
    print(f'DETAIL_NAV_OK: {count} details, {len(CATEGORIES)} categories')


if __name__ == '__main__':
    main()

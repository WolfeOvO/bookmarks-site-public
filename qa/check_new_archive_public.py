#!/usr/bin/env python3
"""Read every newly archived public page back against both built trees."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import posixpath
import re
import time
from urllib.parse import unquote, urljoin, urlparse

from bs4 import BeautifulSoup, SoupStrainer
from functools import lru_cache
import requests

ROOT = Path('/srv/bookmarks/mkdocs')
SITES = ('ygpy', 'xszn')


def article(raw):
    soup = BeautifulSoup(raw.decode('utf-8'), 'lxml', parse_only=SoupStrainer('article'))
    return soup.select_one('article.md-content__inner')


def plain(node):
    return re.sub(r'\s+', ' ', node.get_text(' ', strip=True))


@lru_cache(maxsize=256)
def local_article(path):
    return article(Path(path).read_bytes())


def verify_one(tree, prefix, rel, stamp):
    page = ROOT/tree/rel/'index.html'
    expected = article(page.read_bytes())
    if expected is None:
        raise ValueError(f'missing built article: {page}')
    url = 'https://docs.example.com/bookmarks/'+prefix+rel+'/'
    response = requests.get(url, params={'source_acceptance':stamp}, timeout=60,
                            headers={'User-Agent':'Mozilla/5.0 BookmarkArchiveAcceptance'})
    response.raise_for_status()
    actual = article(response.content)
    if actual is None or plain(actual) != plain(expected):
        raise ValueError(f'public article mismatch: {url}')
    source = re.search(r'^source_url: (.+)$', (ROOT/'docs'/rel/'index.md').read_text(), re.M)
    if source:
        exact = source.group(1).strip('"')
        if not actual.select_one('a[href="'+exact+'"]'):
            raise ValueError(f'missing exact original link: {url} -> {exact}')
        if not actual.select_one('a[href="https://creativecommons.org/licenses/by-nc-nd/4.0/"]'):
            raise ValueError(f'missing license: {url}')
    errors = []
    for a in actual.select('a[href]'):
        href = a['href']
        absolute = urlparse(urljoin(url, href))
        if absolute.netloc != 'docs.example.com':
            continue
        base = '/bookmarks/'+prefix
        if not absolute.path.startswith(base):
            errors.append(f'escaped build scope: {href}')
            continue
        location = unquote(absolute.path[len(base):])
        path = ROOT/tree/location
        if path.is_dir():
            path = path/'index.html'
        if not path.exists():
            errors.append(f'missing local built target: {href} -> {location}')
            continue
        if absolute.fragment and location.startswith(('archive/ygpy/', 'archive/xszn/')):
            target = actual if absolute.path == urlparse(url).path else local_article(str(path))
            anchor = unquote(absolute.fragment)
            if target is None or not target.find(id=anchor):
                errors.append(f'missing anchor: {href} -> {anchor}')
    if errors:
        raise ValueError(f'{url}: '+ '; '.join(errors[:10]))
    return dict(url=url, path=rel, status=response.status_code,
                source_url=source.group(1) if source else None,
                body_sha256=hashlib.sha256(plain(actual).encode()).hexdigest(),
                links=len(actual.select('a[href]')), headings=len(actual.select('h1,h2,h3,h4,h5,h6')))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rels = sorted({p.parent.relative_to(ROOT/'docs').as_posix()
                   for site in SITES for p in (ROOT/'docs/archive'/site).rglob('index.md')})
    if not rels or any(not (ROOT/'docs/archive'/site/'index.md').exists() for site in SITES):
        raise ValueError('Both new source archives must exist before public acceptance')
    expected_sources = {}
    for site in SITES:
        pages = json.loads((Path('/srv/bookmarks/upstream/new-sources')/site/'pages.json').read_text())
        expected_sources[site] = {p['url'] for p in pages}
        collected = set()
        for path in (ROOT/'docs/archive'/site).rglob('index.md'):
            source = re.search(r'^source_url: (.+)$', path.read_text(), re.M)
            if source:
                collected.add(source.group(1).strip('"'))
        if collected != expected_sources[site]:
            raise ValueError(f'{site} source census mismatch: missing={sorted(expected_sources[site]-collected)}, extra={sorted(collected-expected_sources[site])}')
    rows, failures = [], []
    stamp = int(time.time())
    tasks = [(tree,prefix,rel) for tree,prefix in [('site',''),('zpreview-site','new/')]
             for rel in rels]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(verify_one,tree,prefix,rel,stamp):(tree,rel) for tree,prefix,rel in tasks}
        for f in as_completed(futures):
            try:
                rows.append(f.result())
            except Exception as e:
                failures.append(dict(target=futures[f],error=str(e)))
            args.out.write_text(json.dumps(dict(expected=len(tasks),verified=len(rows),rows=sorted(rows,key=lambda r:r['url']),failures=failures),ensure_ascii=False,indent=2))
    # Check homepage navigation and direct external links on each live build.
    entry_rows=[]
    for prefix in ['', 'new/']:
        base='https://docs.example.com/bookmarks/'+prefix
        response=requests.get(base,params={'source_acceptance':stamp},timeout=60)
        response.raise_for_status()
        node=article(response.content)
        hrefs={urljoin(base,a['href']) for a in node.select('a[href]')}
        for href in [base+'archive/ygpy/',base+'archive/xszn/','https://ygpy.net/','https://xszn.org/zh/']:
            if href not in hrefs:
                failures.append(dict(target=base,error='missing home entry '+href))
        entry_rows.append(dict(url=base,status=response.status_code,links=len(hrefs)))
    result=dict(expected=len(tasks),verified=len(rows),rows=sorted(rows,key=lambda r:r['url']),entries=entry_rows,failures=failures)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(expected=len(tasks),verified=len(rows),failures=failures,report=str(args.out)),ensure_ascii=False))
    return bool(failures) or len(rows)!=len(tasks)


if __name__=='__main__':
    raise SystemExit(main())

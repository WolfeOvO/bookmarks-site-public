#!/usr/bin/env python3
"""Fetch upstream imported bookmarks into an isolated staging transaction.

No production writes, publishing, or credential guessing. Failed source groups
retain byte-for-byte previous raw inputs AND Markdown. The paid 7z snapshot has
no public update feed: its landing page is checked but existing files are kept.
Exit 2 means a usable partial stage with reported errors/blocked sources.

Run with /srv/site-archive/venv/bin/python (requests, bs4, lxml).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
XS_BASE = 'https://xiaoshuai.site'
RC_BASE = 'https://www.runningcheese.com'
CN_BASE = 'https://www.runningcheese.cn'
TOPICS = ('07', '13', '14', '15', '16', '17', '18', '19', '20', '21',
          '22', '27', '31', '32', '33', '34', '35', '36', '39', '40', '41', '42')
TABLE_TOPICS = set(TOPICS) - {'07', '21', '41', '42'}


def importer():
    spec = importlib.util.spec_from_file_location('staged_import_external', ROOT/'scripts/import_external.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RefreshError(Exception):
    """A safe, body-free diagnostic suitable for reports."""


def network_fetch(url):
    # Deliberately no persistent response cache and no 304 shortcuts. Do not
    # expose response bodies, query strings, cookies or credentials in reports.
    response = requests.get(url, timeout=(10, 45), headers={
        'User-Agent': 'BookmarksUpstreamSync/1.0 (+https://nav.example.com/)',
        'Cache-Control': 'no-cache, no-store', 'Pragma': 'no-cache',
    })
    if response.status_code != 200:
        raise RefreshError(f'HTTP {response.status_code}')
    response.encoding = response.apparent_encoding or 'utf-8'
    return response.text


def diagnostic(exc):
    return str(exc) if isinstance(exc, RefreshError) else type(exc).__name__


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def content_article(text):
    soup = BeautifulSoup(text, 'lxml')
    article = soup.select_one('.article-content') or soup.find('article')
    if article is None or len(article.get_text(' ', strip=True)) < 50:
        raise RefreshError('missing article content (blocked or upstream layout changed)')
    return article


def checked_tables(text, mod):
    if not mod.rc_sections(text) or not mod.table_entries(BeautifulSoup(text, 'lxml')):
        raise RefreshError('missing bookmark tables (blocked or upstream layout changed)')


def refresh(staging_root, *, source_dir=ROOT/'import-src',
            existing_output_dir=ROOT/'docs/imported', fetch=None, report_path=None):
    """Return a JSON-safe manifest; only write within a fresh staging directory.

    fetch(url)->str can be injected for deterministic tests. Each author/list/
    topic aggregate is committed to the stage only after BOTH parse validation
    and generation succeed. A single failed author page rolls back its index.
    Parent coordinator owns promotion, locks, counter updates, builds and cron.
    """
    mod = importer()
    source_dir, existing_output_dir = Path(source_dir).resolve(), Path(existing_output_dir).resolve()
    staging_root = Path(staging_root).resolve()
    for forbidden in (ROOT/'docs', ROOT/'import-src', source_dir, existing_output_dir):
        forbidden = forbidden.resolve()
        if staging_root == forbidden or forbidden in staging_root.parents:
            raise ValueError('staging root must be outside production/source trees')
        if report_path is not None:
            destination = Path(report_path).resolve()
            if destination == forbidden or forbidden in destination.parents:
                raise ValueError('report destination must be outside production/source trees')
    staging_root.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='imported-', dir=staging_root))
    raw, generated = run/'raw', run/'generated/imported'
    shutil.copytree(source_dir, raw)
    shutil.copytree(existing_output_dir, generated)
    now = datetime.now(timezone.utc)
    report = {'schema_version': 1, 'started_at': now.isoformat(),
              'crawl_date': now.date().isoformat(), 'run_path': str(run),
              'raw_path': str(raw), 'generated_path': str(generated),
              'raw_source_dir': str(raw), 'output_dir': str(generated),
              'staged_docs': str(run/'generated'), 'supported_outputs': ['imported/'],
              'sources': [], 'errors': [], 'changes': [], 'outputs': [],
              'promotable_outputs': [], 'offline': [], 'pages': {}}
    fetch = fetch or network_fetch

    def group(identity, urls, outputs, gather, *, static=False):
        entry = {'id': identity, 'urls': urls, 'outputs': ['imported/'+n for n in outputs],
                 'status': 'error', 'requests': []}
        for name in outputs:
            report['pages'][name] = {'source': identity, 'promotable': False,
                                     'status': 'retained_previous'}
        report['sources'].append(entry)
        def get(url):
            # URLs in requests are redacted to path only; protected AJAX query
            # values are never persisted to the manifest.
            safe_url = urlsplit(url)._replace(query='', fragment='').geturl()
            detail = {'url': safe_url}
            entry['requests'].append(detail)
            try:
                result = fetch(url)
                detail['status'] = 'fetched'
                return result
            except Exception as exc:
                detail.update(status='error', error=diagnostic(exc))
                raise
        try:
            updates, metadata = gather(get)
            entry.update(metadata)
            entry['raw_files'] = sorted(updates)
            if static:
                entry['status'] = 'static_snapshot'
                return
            # Validate and render in a private source copy. No partially fetched
            # group can overwrite the retained raw baseline or existing page.
            with tempfile.TemporaryDirectory(prefix='group-', dir=run) as tmp:
                candidate = Path(tmp)/'raw'
                shutil.copytree(raw, candidate)
                for path, text in updates.items():
                    target = candidate/path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text, encoding='utf-8')
                out = Path(tmp)/'generated'
                mod.generate(candidate, out, report['crawl_date'], outputs=outputs)
                for name in outputs:
                    if not (out/name).is_file() or not (out/name).stat().st_size:
                        raise RefreshError('generator did not produce a supported output')
                for path in updates:
                    target = raw/path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(candidate/path, target)
                for name in outputs:
                    shutil.copyfile(out/name, generated/name)
            entry['status'] = 'refreshed'
            report['outputs'].extend(entry['outputs'])
            report['promotable_outputs'].extend(outputs)
            for name in outputs:
                report['pages'][name].update(promotable=True, status='refreshed',
                                             raw_files=entry['raw_files'],
                                             verified_urls=[d['url'] for d in entry['requests']
                                                            if d['status'] == 'fetched'])
        except Exception as exc:
            message = diagnostic(exc)
            entry.update(status='blocked' if ('HTTP 403' in message or 'HTTP 429' in message or 'authentication required' in message) else 'error', error=message,
                         retained_previous=True)
            report['errors'].append({'source': identity, 'error': message, 'status': entry['status']})

    for user, _, _, _ in mod.XS_USERS:
        url = f'{XS_BASE}/api/public/user/{user}/rendered-pages'
        def gather_xs(get, user=user, url=url):
            pages = json.loads(get(url))
            if not isinstance(pages, list) or not pages or not all(isinstance(p, dict) for p in pages):
                raise RefreshError('invalid or empty rendered-pages index')
            bookmarks = [p for p in pages if p.get('page_type') == 'bookmark']
            if not bookmarks:
                raise RefreshError('empty bookmark page list; keeping previous author')
            updates = {f'xiaoshuai/pages_{user}.json': json_text(pages)}
            seen = set()
            page_errors, empty_pages = [], []
            for page in bookmarks:
                page_id = page.get('page_id', '')
                if not isinstance(page_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', page_id) or page_id in seen:
                    raise RefreshError('invalid or duplicate page_id')
                seen.add(page_id)
                try:
                    data = json.loads(get(f'{XS_BASE}/api/rendered-page/{user}/{page_id}'))
                    if not isinstance(data, dict) or not isinstance(data.get('html_content'), str):
                        raise RefreshError('missing html_content')
                    if not data['html_content'].strip():
                        raise RefreshError('empty html_content')
                    count = mod.render_xs(mod.parse_xs_page(data['html_content']), mod.Dedup())[1]
                    old_path = raw/f'xiaoshuai/html/{user}__{page_id}.html'
                    if not count:
                        old_count = 0
                        if old_path.exists():
                            old_data = json.loads(old_path.read_text())
                            old_count = mod.render_xs(mod.parse_xs_page(old_data['html_content']), mod.Dedup())[1]
                        if old_count or not old_path.exists():
                            raise RefreshError('unexpected empty or unparseable bookmark page')
                        empty_pages.append(page_id)
                    updates[f'xiaoshuai/html/{user}__{page_id}.html'] = json_text(data)
                except Exception as exc:
                    page_errors.append({'page_id': page_id, 'error': diagnostic(exc)})
            report['sources'][-1].update(bookmark_pages=len(bookmarks), empty_pages=empty_pages,
                                         page_errors=page_errors)
            if page_errors:
                raise RefreshError(f'{len(page_errors)} author page errors; author retained')
            previous = json.loads((raw/f'xiaoshuai/pages_{user}.json').read_text())
            known = {p['page_id'] for p in previous if p.get('page_type') == 'bookmark'}
            removed_pages = sorted(known-seen)
            if removed_pages:
                report['sources'][-1]['removed_pages'] = removed_pages
                raise RefreshError(f'{len(removed_pages)} known author pages disappeared; previous author snapshot retained for review')
            return updates, {'bookmark_pages': len(bookmarks), 'new_pages': sorted(seen-known),
                             'removed_pages': removed_pages}
        group(f'xs:{user}', [url], [f'xs-{user}.md'], gather_xs)

    for slug, name, output in [('a', 'rc_a.html', 'rc-list.md'),
                               ('search-engines', 'rc_search-engines.html', 'rc-search.md')]:
        url = f'{RC_BASE}/{slug}'
        def gather_table(get, url=url, name=name):
            text = get(url)
            checked_tables(text, mod)
            return {f'runningcheese/{name}': text}, {}
        group(f'rc:{slug}', [url], [output], gather_table)

    def gather_s02(get):
        text = get(f'{CN_BASE}/s02')
        article = content_article(text)
        if not mod.table_entries(article):
            raise RefreshError('missing S02 bookmark tables')
        return {'runningcheese/rc_cn_s02.html': text}, {}
    group('rc:s02', [f'{CN_BASE}/s02'], ['rc-search-s02.md'], gather_s02)

    def gather_topics(get):
        source = (raw/'runningcheese/rc_cn_s02.html').read_text()
        topics = set(TOPICS)
        topics.update(p.stem[1:] for p in (raw/'runningcheese/cn').glob('s[0-9][0-9].html'))
        # Follow new source-linked sNN topic pages as well as all known pages.
        topics.update(re.findall(r'runningcheese\.cn/s(\d{2})(?:[\s\"\'<>/#?]|$)', source))
        topics.discard('02')
        updates, failed, empty, missing, table_pages = {}, [], [], [], []
        def one(slug):
            url = f'{CN_BASE}/s{slug}'
            try:
                text = get(url)
                article = content_article(text)
                # The importer only consumes tables in h2-delimited sections;
                # unrelated sidebar/footer tables do not make a tutorial into
                # a bookmark topic.
                tables = []
                for h2 in article.find_all('h2'):
                    if mod.norm_text(h2.get_text(' ', strip=True)) in {'目录', '导读', '0、目录', ''}:
                        continue
                    node = h2.find_next_sibling()
                    while node is not None and node.name != 'h2':
                        tables.extend(mod.table_entries(node))
                        node = node.find_next_sibling()
                if slug in TABLE_TOPICS and not tables:
                    raise RefreshError('missing expected topic tables')
                return slug, text, bool(tables), None
            except Exception as exc:
                return slug, None, False, exc
        with ThreadPoolExecutor(max_workers=5) as pool:
            for slug, text, has_tables, exc in pool.map(one, sorted(topics)):
                if exc:
                    if slug in {'41', '42'} and diagnostic(exc) == 'HTTP 404':
                        missing.append('s'+slug)
                    else:
                        failed.append({'page': 's'+slug, 'error': diagnostic(exc)})
                    continue
                updates[f'runningcheese/cn/s{slug}.html'] = text
                (table_pages if has_tables else empty).append('s'+slug)
        # Attach precise coverage even when the aggregate must roll back.
        report['sources'][-1].update(topic_pages=sorted('s'+s for s in topics),
                                     table_pages=table_pages, tutorial_pages=empty,
                                     gone_404=missing, page_errors=failed)
        if failed:
            raise RefreshError(f'{len(failed)} topic fetch/validation errors; aggregate retained')
        if not any(s['id'] == 'rc:s02' and s['status'] == 'refreshed' for s in report['sources']):
            raise RefreshError('S02 topic discovery index not verified; aggregate retained')
        return updates, {}
    group('rc:topics', [f'{CN_BASE}/s{s}' for s in TOPICS], ['rc-search-topics.md'], gather_topics)

    def gather_resources(get):
        text = get(f'{RC_BASE}/b')
        soup = BeautifulSoup(text, 'lxml')
        urls = [urljoin(RC_BASE, s.get('src', '')) for s in soup.select('script[src]')
                if 'action=show_content' in s.get('src', '')]
        if not urls:
            raise RefreshError('missing resource content endpoint')
        endpoint = urls[0]
        if urlsplit(endpoint).hostname != urlsplit(RC_BASE).hostname:
            raise RefreshError('resource endpoint has unexpected origin')
        script = get(endpoint)
        if '`' not in script:
            raise RefreshError('authentication required for resource content; no credentials configured')
        html = script[script.find('`')+1:script.rfind('`')]
        try:
            checked_tables(html, mod)
        except RefreshError:
            raise RefreshError('authentication required or resource content layout changed; previous snapshot retained')
        return {'runningcheese/rc_b.html': text, 'runningcheese/rc_b_content2.js': script}, {}
    group('rc:b', [f'{RC_BASE}/b'], ['rc-resources.md'], gather_resources)

    def gather_college(get):
        text = get(f'{RC_BASE}/c')
        content_article(text)
        return {'runningcheese/rc_c.html': text}, {}
    group('rc:c', [f'{RC_BASE}/c'], ['rc-college.md'], gather_college)

    def gather_paid(get):
        text = get(f'{RC_BASE}/cheesebookmarks')
        article = content_article(text)
        if not any(word in article.get_text() for word in ('付费', '购买', '订阅')):
            raise RefreshError('paid snapshot provenance changed; manual review required')
        return {}, {'reason': 'paid/offline 7z snapshot; no public update feed or authorized download configured',
                    'retained_previous': True, 'raw_inputs': ['runningcheese/rc_bookmarks.7z', 'runningcheese/rc_tree.json']}
    group('rc:paid-bookmarks', [f'{RC_BASE}/cheesebookmarks'],
          sorted(p.name for p in generated.glob('rc-bm-*.md')), gather_paid, static=True)

    paid = next(s for s in report['sources'] if s['id'] == 'rc:paid-bookmarks')
    report['offline'].append({'source': paid['id'], 'outputs': paid['outputs'],
                              'reason': 'paid/offline 7z snapshot; no authorized update source configured',
                              'provenance_status': paid['status']})
    for entry in report['sources']:
        for name in entry['outputs']:
            report['pages'][name.removeprefix('imported/')]['status'] = entry['status']
    report['promotable_outputs'].sort()

    for base, previous, kind in [(generated, existing_output_dir, 'markdown'), (raw, source_dir, 'raw')]:
        for path in sorted(base.rglob('*')):
            if path.is_file():
                relative = path.relative_to(base)
                old = previous/relative
                if not old.exists() or path.read_bytes() != old.read_bytes():
                    report['changes'].append({'kind': kind, 'path': str(relative),
                                              'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                              'new': not old.exists()})
    report['status'] = 'partial' if report['errors'] else 'ok'
    report['finished_at'] = datetime.now(timezone.utc).isoformat()
    # The report destination is intentionally explicit; never point it into docs.
    destination = Path(report_path) if report_path else run/'report.json'
    destination = destination.resolve()
    for forbidden in (ROOT/'docs', ROOT/'import-src', source_dir, existing_output_dir):
        if destination == forbidden or forbidden in destination.parents:
            raise ValueError('report destination must be outside production/source trees')
    destination.parent.mkdir(parents=True, exist_ok=True)
    report['report_path'] = str(destination)
    destination.write_text(json_text(report), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging-root', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--source-dir', type=Path, default=ROOT/'import-src')
    parser.add_argument('--existing-output-dir', type=Path, default=ROOT/'docs/imported')
    args = parser.parse_args()
    report = refresh(args.staging_root, source_dir=args.source_dir,
                     existing_output_dir=args.existing_output_dir, report_path=args.report)
    print(json_text(report))
    return 2 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
